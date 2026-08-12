# Vane

A from-scratch algorithmic trading system. Vane takes a strategy from raw
market data, through backtesting, through paper trading, and finally into live
trading with real capital, with real PnL tracked and reported.

It is the third leg of a systems portfolio:

| Project | Focus |
| --- | --- |
| [Sable](https://github.com/jadencutinha/sable) | a storage engine |
| [Murmur](https://github.com/jadencutinha/murmur) | distributed consensus |
| Vane | a real-time financial system that safely risks actual money |

**Money warning.** Vane can place real orders. It defaults to Alpaca's paper
(simulated) endpoint everywhere and refuses to act on a live account unless you
explicitly opt in. Nothing here is financial advice. You are responsible for any
capital you connect to it.

## Why Python

Research and execution both live in Python here. The research half (data,
backtesting, strategy iteration) is where Python's ecosystem is strongest, and
Vane trades through Alpaca's REST and WebSocket API over the public internet, so
the latency floor is network round-trips rather than language overhead. A
systems language like Rust would optimize a part of the stack that is not the
bottleneck. The `Broker` abstraction in `src/vane/brokers/base.py` keeps a clean
seam so a single hot component could be moved to Rust later without a rewrite,
but that is a future option, not a day-one need.

## Status

Milestone 0, the foundation, is done in this repo: project structure, CI,
config, a broker abstraction, a working Alpaca client, and an end-to-end smoke
test. See `docs/ROADMAP.md` for the full path to live trading.

## Quick start

### 1. Install

```bash
git clone https://github.com/jadencutinha/vane.git
cd vane
make install
source .venv/bin/activate
```

Without make:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Add your Alpaca paper keys

Create a free account at alpaca.markets, switch to Paper Trading, and generate
API keys.

```bash
cp .env.example .env
```

Then edit `.env` and paste in `ALPACA_API_KEY` and `ALPACA_SECRET_KEY`. The
`.env` file is gitignored, so keys never get committed. Vane also reads Alpaca's
own `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` names if you already have those.

### 3. Run the smoke test

```bash
vane smoke
```

This authenticates, prints your account, checks the market clock, and after a
confirmation places a $1 test order on your paper account, then reads it back to
prove the round trip works. It is safe to run repeatedly.

## CLI

```text
vane account          Account summary: equity, cash, buying power, day PnL
vane positions        Open positions with unrealized PnL
vane orders           Recent orders (--status open|closed|all)
vane clock            Is the market open, and the next open and close
vane order AAPL ...   Place an order (market or limit, qty or notional)
vane smoke            End-to-end auth, account read, and test order
vane config           Show effective config with secrets masked
vane version
```

Examples:

```bash
vane account
vane order AAPL --notional 5
vane order AAPL --qty 2 --side sell
vane order MSFT --type limit --qty 1 --limit-price 400
vane orders --status all --limit 10
```

Every money-moving command refuses to run against a live account unless you pass
`--allow-live`, and prompts for confirmation unless you pass `--yes`.

## Project layout

```text
vane/
  src/vane/
    config.py          typed settings from env and .env (pydantic-settings)
    logging.py         console logging setup
    cli.py             Typer CLI (account, orders, smoke, ...)
    brokers/
      base.py          vendor-neutral domain model and Broker interface
      alpaca.py        Alpaca implementation of Broker
  scripts/smoke_test.py  minimal standalone version of the smoke test
  tests/                 offline unit tests, no API keys needed
  docs/ROADMAP.md        data, backtest, paper, live plan
  .github/workflows/     CI: ruff, mypy, pytest on 3.11 and 3.12
  pyproject.toml
```

The core design decision: strategies and risk logic speak only to the `Broker`
interface, never to Alpaca directly. That is what lets the same strategy run
against a backtest engine, a paper account, and a live account by swapping one
implementation.

## Development

```bash
make check
make fmt
make test
```

CI runs ruff, mypy, and pytest on Python 3.11 and 3.12. Tests are fully offline
and never touch the Alpaca API or require credentials.

## License

MIT, see LICENSE.
