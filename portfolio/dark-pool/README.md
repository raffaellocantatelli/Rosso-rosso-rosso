# Dark-pool matching engine — from prototype to tested core

A small, dependency-free Python engine that matches buy and sell orders privately
(a "dark pool"), with an internal ledger that settles every trade atomically.

The interesting part is not the size but the path: `v0/` is the original
prototype, kept unchanged. It ran without errors and still produced wrong trades.
`dark_pool.py` is the rewrite, with tests that are **proven to fail** when the
original defects are put back.

Author: Claudio Terzi. The v0 prototype was provided by the author; the review and
v1 rewrite were done with the help of an AI coding assistant (Claude Code).

## What v0 got wrong

Rows 1–3 were observed by running the v0 demo; rows 4–7 come from reading the code.

| # | Defect in v0 | Effect in the v0 demo | Fix in v1 |
|---|---|---|---|
| 1 | Two market orders were matched at a placeholder price of `1.0` | 2 ETH changed hands at **1 USDT each** | Market orders never rest; an unfilled remainder is cancelled. Every trade price comes from a resting limit order |
| 2 | Only `pending` orders were considered for matching | A buy at 3000, half filled, never matched again, while a market sell went elsewhere at 1.0 | Partially filled orders stay in the book with price-time priority |
| 3 | Trades executed at the buyer's price | BTC traded at 60100 against a seller asking 60000 | Execution at the resting order's price; the buyer gets the difference back |
| 4 | "ZKP" was `f"ZKP_Proof_..._{random.randint(...)}"` | Nothing was proven or hidden | Replaced by an honest SHA-256 commit-reveal (`commitment.py`), explicitly **not** ZK |
| 5 | The router's costs were partly random, and its decision was ignored | Orders went to the internal pool regardless | Removed: no fake routing |
| 6 | No balances: anyone could sell what they did not have | — | Ledger with locked funds; orders without funds are rejected |
| 7 | Float amounts compared with `== 0` | — | `Decimal` everywhere, 8-decimal quantity step |

## What is real and what is not

| Real, tested | Not implemented |
|---|---|
| Price-time priority matching per pair | Blockchain / on-chain settlement |
| Execution at resting price, price-improvement refund | External venues (AMMs, other order books) |
| Self-trade prevention | Zero-knowledge proofs |
| Funds locking, atomic settlement, conservation of assets | Networking, persistence, authentication |
| Cancellation, market-order budget limits | Fees |
| Owners see only their own orders | Concurrency (single-threaded by design) |

This is a learning and portfolio project. **Do not use it with real money.**

## Run it

```bash
python demo.py                 # same six orders as v0, with the corrected result
python -m pytest test_dark_pool.py
python mutations.py            # puts each defect back; every one must be caught
```

Python 3.10+; only `pytest` is needed for the tests.

Demo result: ETH trades `5 @ 3000` and `2 @ 3000`, BTC trades `0.2 @ 60000`. The
market buy for 3 ETH finds no sellers and is cancelled instead of trading at an
invented price. Each asset's total balance is the same before and after.

## Why the tests can be trusted

A test that stays green when the bug is present proves nothing. `mutations.py`
rewrites a temporary copy of the engine eight times, each time putting back one
defect (v0's bugs 1–3, plus removing self-trade prevention, the refund, time
priority, the funds check, and the market-buy budget limit). Then it runs the
suite. All eight are caught, each by the test written for it.

Beyond the targeted tests, a randomised test runs 20 seeds × 300 operations and
checks after **every** operation that:

- no asset is created or destroyed;
- no balance goes negative;
- locked funds equal exactly what open orders still reserve;
- no buy and sell from different owners are left crossed in the book.

## Files

- `dark_pool.py` — engine and ledger
- `commitment.py` — commit-reveal for order details
- `test_dark_pool.py` — tests (37)
- `mutations.py` — mutation check for the tests
- `demo.py` — the v0 scenario, re-run
- `v0/dex_dark_pool.py` — the original prototype, unchanged
