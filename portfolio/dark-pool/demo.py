"""Run the same six orders as v0 and show what the fixed engine does with them."""
from dark_pool import DarkPool, OrderRejected


def main() -> None:
    pool = DarkPool()
    funds = {
        "Alpha": {"USDT": 30_000, "BTC": 1},
        "Beta": {"ETH": 5, "USDT": 20_000},
        "Gamma": {"USDT": 10_000},
        "Delta": {"ETH": 2},
    }
    for owner, assets in funds.items():
        for asset, amount in assets.items():
            pool.ledger.deposit(owner, asset, amount)
    before = pool.ledger.totals()

    orders = [
        ("Alpha", "ETH/USDT", "buy", 10, 3000, "limit"),
        ("Alpha", "BTC/USDT", "sell", 0.5, 60000, "limit"),
        ("Beta", "ETH/USDT", "sell", 5, 2990, "limit"),
        ("Beta", "BTC/USDT", "buy", 0.2, 60100, "limit"),
        ("Gamma", "ETH/USDT", "buy", 3, None, "market"),
        ("Delta", "ETH/USDT", "sell", 2, None, "market"),
    ]
    print("--- orders (status right after submission) ---")
    for owner, pair, side, qty, price, kind in orders:
        try:
            o = pool.submit(owner, pair, side, qty, price, kind)
            print(f"#{o.order_id} {owner:5} {kind:6} {side:4} {qty} {pair} @ {price or 'market'}"
                  f"  -> {o.status.value}, filled {o.filled}")
        except OrderRejected as exc:
            print(f"REJECTED {owner} {side} {qty} {pair}: {exc}")

    print("\n--- trades (price = resting order's price) ---")
    for t in pool.trades:
        print(f"T{t.trade_id} {t.pair} {t.quantity} @ {t.price}  buyer={t.buyer} seller={t.seller}"
              f" aggressor={t.aggressor.value}")

    print("\n--- still resting ---")
    for pair in ("ETH/USDT", "BTC/USDT"):
        for o in pool.resting_orders(pair):
            print(f"#{o.order_id} {o.owner} {o.side.value} {o.remaining} {pair} @ {o.price}")

    print("\n--- balances (available / locked) ---")
    for owner, asset, avail, locked in pool.ledger.balances():
        if avail or locked:
            print(f"{owner:5} {asset:4} {avail:>12} / {locked}")

    assert pool.ledger.totals() == before, "assets were created or destroyed"
    print("\nconservation check: every asset total unchanged")


if __name__ == "__main__":
    main()
