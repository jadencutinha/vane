"""Vane command-line interface."""

from __future__ import annotations

import sys
import uuid
from decimal import Decimal

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from vane import __version__
from vane.brokers import Broker, OrderRequest, OrderSide, OrderType, TimeInForce, build_broker
from vane.config import Settings, get_settings
from vane.logging import setup_logging

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Vane algorithmic trading system CLI.",
)
console = Console()


def _load() -> tuple[Settings, Broker]:
    try:
        settings = get_settings()
        setup_logging(settings.log_level)
        broker = build_broker(settings)
    except Exception as exc:
        console.print(f"[bold red]Error:[/] {exc}")
        console.print(
            "\nCheck that [cyan]ALPACA_API_KEY[/] and [cyan]ALPACA_SECRET_KEY[/] are set "
            "(see [cyan].env.example[/])."
        )
        raise typer.Exit(code=1) from exc
    return settings, broker


def _mode_banner(settings: Settings) -> str:
    if settings.alpaca_paper:
        return "[bold green]PAPER[/] (simulated money)"
    return "[bold red]LIVE[/] (REAL money)"


def _money(value: Decimal | None, currency: str = "USD") -> str:
    if value is None:
        return "-"
    return f"{value:,.2f} {currency}"


def _guard_live(settings: Settings, allow_live: bool) -> None:
    if not settings.alpaca_paper and not allow_live:
        console.print(
            "[bold red]Refusing to act on a LIVE account.[/] "
            "Set ALPACA_PAPER=true, or pass --allow-live if you really mean it."
        )
        raise typer.Exit(code=1)


@app.callback()
def _main() -> None:
    """Vane trading CLI."""


@app.command()
def version() -> None:
    """Print the Vane version."""
    console.print(f"vane {__version__}")


@app.command()
def config() -> None:
    """Show the effective configuration with secrets masked."""
    settings, _ = _load()
    table = Table(show_header=False, box=None)
    table.add_row("Mode", _mode_banner(settings))
    table.add_row("Base URL", settings.alpaca_base_url)
    table.add_row("API key", "set" if settings.alpaca_api_key.get_secret_value() else "MISSING")
    table.add_row(
        "Secret key", "set" if settings.alpaca_secret_key.get_secret_value() else "MISSING"
    )
    table.add_row("Log level", settings.log_level)
    console.print(Panel(table, title="vane config", expand=False))


@app.command()
def account() -> None:
    """Show account equity, cash, buying power, and PnL for the day."""
    settings, broker = _load()
    acct = broker.get_account()
    table = Table(show_header=False, box=None)
    table.add_row("Mode", _mode_banner(settings))
    table.add_row("Account", acct.account_number)
    table.add_row("Status", acct.status)
    table.add_row("Equity", _money(acct.equity, acct.currency))
    table.add_row("Cash", _money(acct.cash, acct.currency))
    table.add_row("Buying power", _money(acct.buying_power, acct.currency))
    change = acct.equity_change
    color = "green" if change >= 0 else "red"
    table.add_row("Today's PnL", f"[{color}]{change:+,.2f} {acct.currency}[/]")
    table.add_row("Day trades", str(acct.daytrade_count))
    if acct.trading_blocked or acct.account_blocked:
        table.add_row("Warning", "[bold red]trading is blocked on this account[/]")
    console.print(Panel(table, title="account", expand=False))


@app.command()
def positions() -> None:
    """List open positions."""
    _, broker = _load()
    rows = broker.get_positions()
    if not rows:
        console.print("No open positions.")
        return
    table = Table(title="positions")
    table.add_column("Symbol")
    table.add_column("Qty", justify="right")
    table.add_column("Avg entry", justify="right")
    table.add_column("Price", justify="right")
    table.add_column("Mkt value", justify="right")
    table.add_column("Unrealized PnL", justify="right")
    for p in rows:
        pl = p.unrealized_pl
        pl_str = "-" if pl is None else f"{pl:+,.2f}"
        color = "green" if (pl or 0) >= 0 else "red"
        table.add_row(
            p.symbol,
            f"{p.qty:g}",
            f"{p.avg_entry_price:,.2f}",
            _money(p.current_price, ""),
            _money(p.market_value, ""),
            f"[{color}]{pl_str}[/]",
        )
    console.print(table)


@app.command()
def orders(
    status: str = typer.Option("open", help="open, closed, or all"),
    limit: int = typer.Option(25, help="Maximum number of orders to show."),
) -> None:
    """List recent orders."""
    _, broker = _load()
    rows = broker.get_orders(status=status, limit=limit)
    if not rows:
        console.print(f"No {status} orders.")
        return
    table = Table(title=f"{status} orders")
    table.add_column("Submitted")
    table.add_column("Symbol")
    table.add_column("Side")
    table.add_column("Type")
    table.add_column("Qty/Notional", justify="right")
    table.add_column("Status")
    table.add_column("Filled avg", justify="right")
    for o in rows:
        size = f"{o.qty:g}" if o.qty is not None else f"${o.notional:g}"
        submitted = o.submitted_at.strftime("%Y-%m-%d %H:%M") if o.submitted_at else "-"
        table.add_row(
            submitted,
            o.symbol,
            o.side.value,
            o.type.value,
            size,
            o.status.value,
            _money(o.filled_avg_price, ""),
        )
    console.print(table)


@app.command()
def clock() -> None:
    """Show whether the market is open and the next open and close."""
    _, broker = _load()
    c = broker.get_clock()
    state = "[bold green]OPEN[/]" if c.is_open else "[bold yellow]CLOSED[/]"
    table = Table(show_header=False, box=None)
    table.add_row("Market", state)
    table.add_row("As of", c.timestamp.strftime("%Y-%m-%d %H:%M:%S %Z"))
    table.add_row("Next open", c.next_open.strftime("%Y-%m-%d %H:%M:%S %Z"))
    table.add_row("Next close", c.next_close.strftime("%Y-%m-%d %H:%M:%S %Z"))
    console.print(Panel(table, title="market clock", expand=False))


@app.command()
def order(
    symbol: str = typer.Argument(..., help="Ticker symbol, e.g. AAPL."),
    side: OrderSide = typer.Option(OrderSide.BUY, case_sensitive=False),
    qty: float | None = typer.Option(None, help="Share quantity, exclusive with notional."),
    notional: float | None = typer.Option(None, help="Dollar amount, market orders only."),
    order_type: OrderType = typer.Option(OrderType.MARKET, "--type", case_sensitive=False),
    limit_price: float | None = typer.Option(None, help="Required for limit and stop-limit."),
    tif: TimeInForce = typer.Option(TimeInForce.DAY, "--tif", case_sensitive=False),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation prompt."),
    allow_live: bool = typer.Option(False, help="Required to place an order on a LIVE account."),
) -> None:
    """Place an order. Defaults to a market buy."""
    settings, broker = _load()
    _guard_live(settings, allow_live)

    req = OrderRequest(
        symbol=symbol.upper(),
        side=side,
        type=order_type,
        qty=Decimal(str(qty)) if qty is not None else None,
        notional=Decimal(str(notional)) if notional is not None else None,
        time_in_force=tif,
        limit_price=Decimal(str(limit_price)) if limit_price is not None else None,
        client_order_id=f"vane-{uuid.uuid4().hex[:12]}",
    )
    try:
        req.validate()
    except ValueError as exc:
        console.print(f"[bold red]Invalid order:[/] {exc}")
        raise typer.Exit(code=1) from exc

    size = f"{req.qty:g} shares" if req.qty is not None else f"${req.notional:g} notional"
    console.print(
        f"About to submit [{_mode_banner(settings)}]: "
        f"[bold]{req.side.value.upper()} {size} of {req.symbol}[/] "
        f"({req.type.value}, {req.time_in_force.value})"
    )
    if not yes and not typer.confirm("Proceed?"):
        console.print("Aborted.")
        raise typer.Exit(code=1)

    placed = broker.submit_order(req)
    console.print(f"[green]Submitted[/] order [bold]{placed.id}[/], status: {placed.status.value}")


@app.command()
def smoke(
    symbol: str = typer.Option("AAPL", help="Symbol to test with."),
    notional: float = typer.Option(1.0, help="Dollar amount for the test order."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation prompt."),
    allow_live: bool = typer.Option(False, help="Required to run against a LIVE account."),
) -> None:
    """Authenticate, read the account, and place a tiny test order end to end."""
    settings, broker = _load()
    _guard_live(settings, allow_live)
    console.rule(f"Vane smoke test: {_mode_banner(settings)}")

    acct = broker.get_account()
    console.print(
        f"[green]Authenticated.[/] Account [bold]{acct.account_number}[/] "
        f"({acct.status}), equity {_money(acct.equity, acct.currency)}, "
        f"buying power {_money(acct.buying_power, acct.currency)}."
    )

    c = broker.get_clock()
    if c.is_open:
        console.print("[green]Market is OPEN[/], a market order should fill promptly.")
    else:
        console.print(
            f"[yellow]Market is CLOSED[/], the test order will queue until "
            f"{c.next_open.strftime('%Y-%m-%d %H:%M %Z')}."
        )

    console.print(
        f"\nPlacing test order: [bold]BUY ${notional:g} of {symbol.upper()}[/] (market, day)."
    )
    if not yes and not typer.confirm("Proceed?"):
        console.print("Aborted before placing an order.")
        raise typer.Exit(code=1)

    req = OrderRequest(
        symbol=symbol.upper(),
        side=OrderSide.BUY,
        type=OrderType.MARKET,
        notional=Decimal(str(notional)),
        time_in_force=TimeInForce.DAY,
        client_order_id=f"vane-smoke-{uuid.uuid4().hex[:8]}",
    )
    placed = broker.submit_order(req)
    console.print(
        f"[green]Order accepted[/], id [bold]{placed.id}[/], status {placed.status.value}."
    )

    fetched = broker.get_order(placed.id)
    console.print(f"Read back order {fetched.id}: status [bold]{fetched.status.value}[/].")

    console.rule("[bold green]Smoke test passed[/]")
    console.print(
        "Config, authentication, account access, and order placement all work.\n"
        "Inspect it with [cyan]vane orders[/] and [cyan]vane positions[/]."
    )


def main() -> None:
    try:
        app()
    except KeyboardInterrupt:
        console.print("\nInterrupted.")
        sys.exit(130)


if __name__ == "__main__":
    main()
