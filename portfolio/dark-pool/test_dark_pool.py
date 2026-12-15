"""Tests for dark_pool.py.

Each test targets a property that v0 got wrong, or an invariant of the ledger.
Every one of them was checked by re-introducing the defect it claims to catch
(see MUTATIONS in the README): if the defect comes back, the test fails.
"""
import random
import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from commitment import commit, verify  # noqa: E402
from dark_pool import DarkPool, OrderRejected, Side, Status  # noqa: E402

D = Decimal


def pool_with(**funds):
    pool = DarkPool()
    for owner, assets in funds.items():
        for asset, amount in assets.items():
            pool.ledger.deposit(owner, asset, amount)
    return pool


def rich(*owners):
    return pool_with(**{o: {"ETH": 1000, "USDT": 10_000_000} for o in owners})


# --- v0 defect 1: market vs market traded at an invented price of 1.0 -------- #
def test_two_market_orders_never_trade():
    pool = rich("A", "B")
    sell = pool.submit("B", "ETH/USDT", "sell", 2, order_type="market")
    buy = pool.submit("A", "ETH/USDT", "buy", 3, order_type="market")
    assert pool.trades == []
    assert sell.status is Status.CANCELLED and buy.status is Status.CANCELLED
    assert pool.ledger.available("B", "ETH") == 1000  # lock released


def test_every_trade_price_comes_from_a_limit_order():
    pool = rich("A", "B", "C")
    pool.submit("A", "ETH/USDT", "sell", 1, order_type="market")
    pool.submit("B", "ETH/USDT", "sell", 1, 2990)
    pool.submit("C", "ETH/USDT", "buy", 3, order_type="market")
    assert [t.price for t in pool.trades] == [D(2990)]


# --- v0 defect 2: partially filled orders were never matched again ---------- #
def test_partially_filled_order_keeps_matching():
    pool = rich("A", "B", "C")
    big = pool.submit("A", "ETH/USDT", "buy", 10, 3000)
    pool.submit("B", "ETH/USDT", "sell", 5, 2990)
    assert big.status is Status.PARTIALLY_FILLED and big.remaining == 5
    pool.submit("C", "ETH/USDT", "sell", 2, order_type="market")
    assert big.remaining == 3
    assert pool.trades[-1].buy_order_id == big.order_id
    assert pool.trades[-1].price == D(3000)


# --- pricing and priority ------------------------------------------------------ #
def test_trade_executes_at_resting_price_and_refunds_the_difference():
    pool = pool_with(A={"BTC": 1}, B={"USDT": 20_000})
    pool.submit("A", "BTC/USDT", "sell", D("0.5"), 60000)
    pool.submit("B", "BTC/USDT", "buy", D("0.2"), 60100)
    assert pool.trades[0].price == D(60000)
    # B locked 0.2*60100 = 12020, paid 12000, got 20 back
    assert pool.ledger.available("B", "USDT") == D(20_000) - D(12_000)
    assert pool.ledger.locked("B", "USDT") == 0


def test_best_price_first_then_oldest_first():
    pool = rich("S1", "S2", "S3", "B")
    worse = pool.submit("S1", "ETH/USDT", "sell", 1, 3010)
    first = pool.submit("S2", "ETH/USDT", "sell", 1, 3000)
    second = pool.submit("S3", "ETH/USDT", "sell", 1, 3000)
    pool.submit("B", "ETH/USDT", "buy", 2, 3010)
    assert [t.sell_order_id for t in pool.trades] == [first.order_id, second.order_id]
    assert worse.status is Status.OPEN


def test_limit_orders_that_do_not_cross_rest():
    pool = rich("A", "B")
    pool.submit("A", "ETH/USDT", "buy", 1, 2900)
    pool.submit("B", "ETH/USDT", "sell", 1, 3000)
    assert pool.trades == [] and len(pool.resting_orders("ETH/USDT")) == 2


def test_no_self_trade():
    pool = rich("A", "B")
    pool.submit("A", "ETH/USDT", "sell", 1, 3000)
    own_buy = pool.submit("A", "ETH/USDT", "buy", 1, 3000)
    assert pool.trades == [] and own_buy.status is Status.OPEN
    pool.submit("B", "ETH/USDT", "sell", 1, 3000)
    assert pool.trades[0].buyer == "A" and pool.trades[0].seller == "B"


# --- funds ----------------------------------------------------------------------- #
def test_order_without_funds_is_rejected_and_changes_nothing():
    pool = pool_with(A={"USDT": 100})
    with pytest.raises(OrderRejected):
        pool.submit("A", "ETH/USDT", "buy", 1, 3000)
    assert pool.ledger.available("A", "USDT") == 100
    assert pool.orders_of("A") == []


def test_market_buy_stops_when_money_runs_out():
    pool = pool_with(A={"USDT": 4500}, B={"ETH": 5})
    pool.submit("B", "ETH/USDT", "sell", 5, 3000)
    buy = pool.submit("A", "ETH/USDT", "buy", 5, order_type="market")
    assert buy.filled == D("1.5") and buy.status is Status.CANCELLED
    assert pool.ledger.available("A", "USDT") == 0


def test_cancel_releases_exactly_what_is_left():
    pool = rich("A", "B")
    buy = pool.submit("A", "ETH/USDT", "buy", 10, 3000)
    pool.submit("B", "ETH/USDT", "sell", 4, 3000)
    pool.cancel("A", buy.order_id)
    assert pool.ledger.locked("A", "USDT") == 0
    assert pool.ledger.available("A", "USDT") == D(10_000_000) - 4 * D(3000)
    with pytest.raises(KeyError):
        pool.cancel("B", buy.order_id)  # not B's order


def test_owner_sees_only_own_orders():
    pool = rich("A", "B")
    pool.submit("A", "ETH/USDT", "buy", 1, 2900)
    pool.submit("B", "ETH/USDT", "sell", 1, 3100)
    assert {o.owner for o in pool.orders_of("A")} == {"A"}


@pytest.mark.parametrize("args", [
    ("ETH/USDT", "buy", 0, 3000, "limit"),
    ("ETH/USDT", "buy", 1, None, "limit"),
    ("ETH/USDT", "buy", 1, 3000, "market"),
    ("ETHUSDT", "buy", 1, 3000, "limit"),
    ("ETH/USDT", "buy", D("0.000000001"), 3000, "limit"),
])
def test_invalid_orders_are_rejected(args):
    with pytest.raises(OrderRejected):
        rich("A").submit("A", *args)


# --- ledger invariants under random load ------------------------------------------ #
@pytest.mark.parametrize("seed", range(20))
def test_random_load_conserves_assets_and_keeps_locks_consistent(seed):
    rng = random.Random(seed)
    owners = ["A", "B", "C", "D"]
    pool = pool_with(**{o: {"ETH": rng.randint(1, 50), "USDT": rng.randint(1_000, 200_000)}
                        for o in owners})
    totals = pool.ledger.totals()
    for _ in range(300):
        owner = rng.choice(owners)
        if rng.random() < 0.15:
            mine = [o for o in pool.orders_of(owner)
                    if o.status in (Status.OPEN, Status.PARTIALLY_FILLED)]
            if mine:
                pool.cancel(owner, rng.choice(mine).order_id)
            continue
        side = rng.choice(["buy", "sell"])
        qty = D(rng.randint(1, 500)) / 100
        try:
            if rng.random() < 0.3:
                pool.submit(owner, "ETH/USDT", side, qty, order_type="market")
            else:
                pool.submit(owner, "ETH/USDT", side, qty, rng.randint(2900, 3100))
        except OrderRejected:
            pass

        assert pool.ledger.totals() == totals
        resting = pool.resting_orders("ETH/USDT")
        for o in owners:
            assert pool.ledger.available(o, "ETH") >= 0 and pool.ledger.available(o, "USDT") >= 0
            own = [r for r in resting if r.owner == o]
            assert pool.ledger.locked(o, "ETH") == sum((r.locked for r in own if r.side is Side.SELL), D(0))
            assert pool.ledger.locked(o, "USDT") == sum((r.locked for r in own if r.side is Side.BUY), D(0))
        # no two different owners left crossed in the book
        for b in (r for r in resting if r.side is Side.BUY):
            for s in (r for r in resting if r.side is Side.SELL):
                assert b.owner == s.owner or b.price < s.price
    assert pool.trades, "the random load should produce some trades"


# --- commitment -------------------------------------------------------------------- #
def test_commitment_verifies_and_detects_tampering():
    c, salt = commit("A", "ETH/USDT", "buy", "limit", "10", "3000")
    assert verify(c, salt, "A", "ETH/USDT", "buy", "limit", D("10.0"), 3000)
    assert not verify(c, salt, "A", "ETH/USDT", "buy", "limit", 11, 3000)
    assert not verify(c, b"\x00" * 32, "A", "ETH/USDT", "buy", "limit", 10, 3000)
    c2, _ = commit("A", "ETH/USDT", "buy", "limit", "10", "3000")
    assert c2 != c  # fresh salt: equal orders do not give equal commitments
