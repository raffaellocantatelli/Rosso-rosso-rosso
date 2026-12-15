"""dark_pool.py — a minimal dark-pool matching engine (simulation).

What it does, for real:
  * price-time priority matching per trading pair;
  * trades execute at the price of the *resting* order (standard convention);
  * market orders never rest: an unfilled remainder is cancelled, so two market
    orders can never meet and no price is ever invented;
  * partially filled limit orders stay in the book and keep matching;
  * self-trade prevention (an owner never trades with itself);
  * an internal ledger with locked funds: an order is accepted only if its
    owner can pay for it, and every trade settles atomically on the ledger;
  * owners only see their own orders (no public book).

What it does NOT do (see README): no blockchain, no external venues, no
zero-knowledge proofs, no networking, no persistence.
"""
from __future__ import annotations

import itertools
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import ROUND_DOWN, Decimal
from enum import Enum
from typing import Optional

QTY_STEP = Decimal("0.00000001")  # smallest tradable quantity (8 decimals)


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"


class Status(str, Enum):
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"


class OrderRejected(Exception):
    """The order is invalid or its owner cannot pay for it."""


def to_decimal(value) -> Decimal:
    """Convert via str so that 0.1 stays 0.1 instead of a binary float."""
    return value if isinstance(value, Decimal) else Decimal(str(value))


def split_pair(pair: str) -> tuple[str, str]:
    parts = pair.split("/")
    if len(parts) != 2 or not all(parts) or parts[0] == parts[1]:
        raise OrderRejected(f"invalid pair {pair!r}, expected BASE/QUOTE")
    return parts[0], parts[1]


# --------------------------------------------------------------------------- #
# Ledger
# --------------------------------------------------------------------------- #
class Ledger:
    """Balances per (owner, asset), split into available and locked."""

    def __init__(self) -> None:
        self._available: dict[tuple[str, str], Decimal] = defaultdict(Decimal)
        self._locked: dict[tuple[str, str], Decimal] = defaultdict(Decimal)

    def deposit(self, owner: str, asset: str, amount) -> None:
        amount = to_decimal(amount)
        if amount <= 0:
            raise ValueError("deposit must be positive")
        self._available[(owner, asset)] += amount

    def available(self, owner: str, asset: str) -> Decimal:
        return self._available[(owner, asset)]

    def locked(self, owner: str, asset: str) -> Decimal:
        return self._locked[(owner, asset)]

    def lock(self, owner: str, asset: str, amount: Decimal) -> None:
        if self._available[(owner, asset)] < amount:
            raise OrderRejected(
                f"{owner} has {self._available[(owner, asset)]} {asset} available, needs {amount}"
            )
        self._available[(owner, asset)] -= amount
        self._locked[(owner, asset)] += amount

    def unlock(self, owner: str, asset: str, amount: Decimal) -> None:
        self._take(self._locked, owner, asset, amount)
        self._available[(owner, asset)] += amount

    def pay_from_locked(self, payer: str, payee: str, asset: str, amount: Decimal) -> None:
        self._take(self._locked, payer, asset, amount)
        self._available[(payee, asset)] += amount

    def pay_from_available(self, payer: str, payee: str, asset: str, amount: Decimal) -> None:
        self._take(self._available, payer, asset, amount)
        self._available[(payee, asset)] += amount

    def totals(self) -> dict[str, Decimal]:
        """Total of each asset across all owners, available + locked."""
        out: dict[str, Decimal] = defaultdict(Decimal)
        for (_, asset), value in itertools.chain(self._available.items(), self._locked.items()):
            out[asset] += value
        return dict(out)

    def balances(self) -> list[tuple[str, str, Decimal, Decimal]]:
        keys = sorted(set(self._available) | set(self._locked))
        return [(o, a, self._available[(o, a)], self._locked[(o, a)]) for o, a in keys]

    @staticmethod
    def _take(bucket, owner: str, asset: str, amount: Decimal) -> None:
        if amount < 0 or bucket[(owner, asset)] < amount:
            # A bug in the engine, never a user error: fail loudly.
            raise AssertionError(f"ledger would go negative: {owner} {asset} {amount}")
        bucket[(owner, asset)] -= amount


# --------------------------------------------------------------------------- #
# Orders and trades
# --------------------------------------------------------------------------- #
@dataclass
class Order:
    order_id: int
    owner: str
    pair: str
    side: Side
    order_type: OrderType
    quantity: Decimal
    price: Optional[Decimal]
    seq: int
    remaining: Decimal = field(init=False)
    status: Status = Status.OPEN
    locked: Decimal = Decimal(0)  # funds still locked for this order

    def __post_init__(self) -> None:
        self.remaining = self.quantity

    @property
    def filled(self) -> Decimal:
        return self.quantity - self.remaining


@dataclass(frozen=True)
class Trade:
    trade_id: int
    pair: str
    buy_order_id: int
    sell_order_id: int
    buyer: str
    seller: str
    quantity: Decimal
    price: Decimal
    aggressor: Side


# --------------------------------------------------------------------------- #
# Engine
# --------------------------------------------------------------------------- #
class DarkPool:
    def __init__(self, ledger: Optional[Ledger] = None) -> None:
        self.ledger = ledger or Ledger()
        self._orders: dict[int, Order] = {}
        self._books: dict[str, dict[Side, list[Order]]] = defaultdict(
            lambda: {Side.BUY: [], Side.SELL: []}
        )
        self.trades: list[Trade] = []
        self._order_ids = itertools.count(1)
        self._seq = itertools.count(1)
        self._trade_ids = itertools.count(1)

    # ---- public API ------------------------------------------------------- #
    def submit(self, owner: str, pair: str, side, quantity, price=None,
               order_type=OrderType.LIMIT) -> Order:
        side, order_type = Side(side), OrderType(order_type)
        base, quote = split_pair(pair)
        quantity = to_decimal(quantity)
        if quantity <= 0 or quantity != quantity.quantize(QTY_STEP, rounding=ROUND_DOWN):
            raise OrderRejected(f"quantity must be positive with at most 8 decimals, got {quantity}")
        if order_type is OrderType.LIMIT:
            if price is None or to_decimal(price) <= 0:
                raise OrderRejected("a limit order needs a positive price")
            price = to_decimal(price)
        elif price is not None:
            raise OrderRejected("a market order must not carry a price")

        order = Order(next(self._order_ids), owner, pair, side, order_type, quantity, price,
                      next(self._seq))

        # Lock what the order may need. A market buy has no price to lock
        # against: it pays each fill from available funds and stops when
        # they run out.
        if side is Side.SELL:
            self.ledger.lock(owner, base, quantity)
            order.locked = quantity
        elif order_type is OrderType.LIMIT:
            need = quantity * price
            self.ledger.lock(owner, quote, need)
            order.locked = need

        self._orders[order.order_id] = order
        self._match(order, base, quote)

        if order.remaining > 0:
            if order_type is OrderType.LIMIT:
                self._books[pair][side].append(order)
            else:
                self._close(order, base, quote, Status.CANCELLED)
        return order

    def cancel(self, owner: str, order_id: int) -> Order:
        order = self._orders.get(order_id)
        if order is None or order.owner != owner:
            raise KeyError(order_id)  # same answer for "missing" and "not yours"
        if order.status not in (Status.OPEN, Status.PARTIALLY_FILLED):
            return order
        self._books[order.pair][order.side].remove(order)
        self._close(order, *split_pair(order.pair), Status.CANCELLED)
        return order

    def orders_of(self, owner: str) -> list[Order]:
        """What an owner can see: only their own orders. There is no public book."""
        return [o for o in self._orders.values() if o.owner == owner]

    def resting_orders(self, pair: str) -> list[Order]:
        """Operator view, used by tests and the demo."""
        book = self._books.get(pair)
        return [] if book is None else book[Side.BUY] + book[Side.SELL]

    # ---- matching ----------------------------------------------------------- #
    def _candidates(self, incoming: Order) -> list[Order]:
        """Resting opposite orders, best price first, then oldest first."""
        if incoming.side is Side.BUY:
            book = self._books[incoming.pair][Side.SELL]
            return sorted(book, key=lambda o: (o.price, o.seq))
        book = self._books[incoming.pair][Side.BUY]
        return sorted(book, key=lambda o: (-o.price, o.seq))

    @staticmethod
    def _crosses(incoming: Order, resting_price: Decimal) -> bool:
        if incoming.order_type is OrderType.MARKET:
            return True
        if incoming.side is Side.BUY:
            return incoming.price >= resting_price
        return incoming.price <= resting_price

    def _match(self, incoming: Order, base: str, quote: str) -> None:
        for resting in self._candidates(incoming):
            if incoming.remaining == 0:
                break
            if resting.owner == incoming.owner:
                continue  # self-trade prevention
            if not self._crosses(incoming, resting.price):
                break  # candidates are sorted: nothing further can cross
            price = resting.price  # resting orders are always limit orders
            qty = min(incoming.remaining, resting.remaining)
            if incoming.side is Side.BUY and incoming.order_type is OrderType.MARKET:
                affordable = (self.ledger.available(incoming.owner, quote) / price).quantize(
                    QTY_STEP, rounding=ROUND_DOWN)
                qty = min(qty, affordable)
                if qty <= 0:
                    break
            buy, sell = (incoming, resting) if incoming.side is Side.BUY else (resting, incoming)
            self._settle(buy, sell, qty, price, base, quote, aggressor=incoming.side)

    def _settle(self, buy: Order, sell: Order, qty: Decimal, price: Decimal,
                base: str, quote: str, aggressor: Side) -> None:
        cost = qty * price
        # Seller delivers base from its lock.
        self.ledger.pay_from_locked(sell.owner, buy.owner, base, qty)
        sell.locked -= qty
        # Buyer pays quote.
        if buy.order_type is OrderType.LIMIT:
            reserved = qty * buy.price  # what was locked for this quantity
            self.ledger.pay_from_locked(buy.owner, sell.owner, quote, cost)
            self.ledger.unlock(buy.owner, quote, reserved - cost)  # price improvement
            buy.locked -= reserved
        else:
            self.ledger.pay_from_available(buy.owner, sell.owner, quote, cost)

        for order in (buy, sell):
            order.remaining -= qty
            order.status = Status.FILLED if order.remaining == 0 else Status.PARTIALLY_FILLED
            if order.status is Status.FILLED:
                book = self._books[order.pair][order.side]
                if order in book:
                    book.remove(order)
                if order.locked:  # cannot happen with exact Decimal math; keep the ledger honest anyway
                    self._release(order, base, quote)

        self.trades.append(Trade(next(self._trade_ids), buy.pair, buy.order_id, sell.order_id,
                                 buy.owner, sell.owner, qty, price, aggressor))

    def _release(self, order: Order, base: str, quote: str) -> None:
        asset = base if order.side is Side.SELL else quote
        if order.locked:
            self.ledger.unlock(order.owner, asset, order.locked)
            order.locked = Decimal(0)

    def _close(self, order: Order, base: str, quote: str, status: Status) -> None:
        self._release(order, base, quote)
        order.status = status
