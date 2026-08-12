# Vane Roadmap

The end state: a bot running a validated strategy against a live brokerage
account, with real PnL tracked and reported. The guiding principle is that
capital is only ever exposed after each earlier stage has earned trust. Every
milestone is shippable and demoable on its own.

Status markers: [x] done, [>] next, [ ] planned.

## M0: Foundation [x]

- [x] Language and tooling decision (Python) and project structure (src layout).
- [x] Version control and CI (ruff, mypy, pytest on 3.11 and 3.12).
- [x] Typed configuration and secret handling (.env, never committed).
- [x] Vendor-neutral Broker interface and Alpaca implementation.
- [x] CLI: account, positions, orders, clock, order, smoke.
- [x] End-to-end smoke test: authenticate, read account, place a test order.

## M1: Market data [>]

- [ ] Historical bars, quotes, and trades ingestion from Alpaca Market Data.
- [ ] A local time-series store (start with Parquet on disk, consider DuckDB).
- [ ] A DataFeed abstraction mirroring Broker: one interface for historical
      replay (backtest) and live streaming (paper and live).
- [ ] Data hygiene: timezone normalization, session and holiday calendars,
      splits and dividends, gap detection, dedup.
- [ ] Live WebSocket streaming with reconnect and backfill.

## M2: Backtesting engine [ ]

- [ ] Event loop over historical data with no look-ahead (bar-close decisions).
- [ ] A Strategy interface producing target positions or orders, speaking only
      to the domain model from M0.
- [ ] A simulated Broker with the same interface as Alpaca, with a realistic
      fill model: slippage, commissions, spread, partial fills.
- [ ] Portfolio and PnL accounting (realized, unrealized, cash, margin).
- [ ] Metrics: total and annualized return, Sharpe, Sortino, max drawdown, hit
      rate, turnover, exposure.
- [ ] A first reference strategy (for example moving-average crossover).

## M3: Validation and research rigor [ ]

- [ ] Train and test splits, walk-forward, out-of-sample discipline.
- [ ] Parameter sweeps with awareness of multiple-testing bias.
- [ ] Transaction-cost sensitivity and capacity analysis.
- [ ] Benchmark comparison (buy-and-hold, SPY).
- [ ] A reproducible research report per strategy (config plus results).

## M4: Risk management [ ]

- [ ] Pre-trade checks: max position size, max order notional, symbol
      allow-list, buying-power and concentration limits.
- [ ] Portfolio limits: gross and net exposure, per-name and sector caps.
- [ ] Kill switch: halt on daily loss limit, error rate, or data staleness.
- [ ] Idempotent orders (client order IDs) and reconciliation with the broker.

## M5: Paper trading (live loop, fake money) [ ]

- [ ] Long-running scheduler driving the strategy on a real clock.
- [ ] Live data, strategy, risk checks, order execution against paper.
- [ ] State persistence and crash recovery (restart mid-session safely).
- [ ] Structured logging, metrics, and alerting on fills and errors.
- [ ] A daily PnL and positions report.
- [ ] Run it for a sustained period and compare paper results to the backtest.

## M6: Live trading (real capital) [ ]

- [ ] Go-live checklist and an explicit, auditable live-mode opt-in.
- [ ] Start with a small, capped amount of real money.
- [ ] Monitor real fills, slippage, and PnL against expectation, reconcile daily.
- [ ] Incident runbook for failures mid-session.

## Cross-cutting

- [ ] Observability: metrics and dashboards for the running system.
- [ ] Reproducibility: pinned deps, deterministic backtests, versioned configs.
- [ ] Testing: broker and data fakes, property tests on accounting invariants.
- [ ] Docs: an architecture overview and a trade-lifecycle page.

## Design invariants

1. One interface, three backends. Strategy and risk code speak only to the
   Broker and DataFeed interfaces, so backtest, paper, and live share a code
   path. If backtest and live behave differently, that is a bug.
2. Safe by default. Paper unless explicitly told otherwise, money-moving actions
   require confirmation and a live opt-in.
3. Decimal for money. No binary floats for cash or quantities.
4. Risk is not optional. Nothing reaches a live broker without passing pre-trade
   checks and honoring the kill switch.
