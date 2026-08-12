"""Minimal standalone version of the broker smoke test.

Prefer `vane smoke`. This wraps the same library as a small readable example.
Run it from an activated venv where the package is installed:

    python scripts/smoke_test.py
    python scripts/smoke_test.py --yes
"""

from __future__ import annotations

import sys
from decimal import Decimal

from vane.brokers import OrderRequest, OrderSide, OrderType, TimeInForce, build_broker
from vane.config import get_settings


def main() -> int:
    auto_yes = "--yes" in sys.argv or "-y" in sys.argv

    settings = get_settings()
    broker = build_broker(settings)
    mode = "PAPER" if settings.alpaca_paper else "LIVE"

    if not settings.alpaca_paper:
        print("Refusing to run the smoke test against a LIVE account. Set ALPACA_PAPER=true.")
        return 1

    print(f"[{mode}] Authenticating and reading account...")
    acct = broker.get_account()
    print(
        f"  Account {acct.account_number} ({acct.status}): "
        f"equity ${acct.equity:,.2f}, buying power ${acct.buying_power:,.2f}"
    )

    clock = broker.get_clock()
    print(f"  Market is {'OPEN' if clock.is_open else 'CLOSED'} (next open {clock.next_open}).")

    if not auto_yes:
        answer = input("Place a $1 market BUY of AAPL on the paper account? [y/N] ").strip().lower()
        if answer not in {"y", "yes"}:
            print("Aborted.")
            return 1

    request = OrderRequest(
        symbol="AAPL",
        side=OrderSide.BUY,
        type=OrderType.MARKET,
        notional=Decimal("1"),
        time_in_force=TimeInForce.DAY,
        client_order_id="vane-standalone-smoke",
    )
    order = broker.submit_order(request)
    print(f"  Order accepted: id={order.id}, status={order.status.value}")
    print("Smoke test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
