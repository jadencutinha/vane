from __future__ import annotations

from decimal import Decimal

import pytest

from vane.brokers.base import (
    Order,
    OrderRequest,
    OrderSide,
    OrderStatus,
    OrderType,
    TimeInForce,
    to_decimal,
)


def test_to_decimal_parses_api_strings() -> None:
    assert to_decimal("1234.56") == Decimal("1234.56")
    assert to_decimal(10) == Decimal("10")
    assert to_decimal(None) is None
    assert to_decimal("not-a-number") is None


def test_order_request_requires_qty_xor_notional() -> None:
    with pytest.raises(ValueError, match="exactly one"):
        OrderRequest(symbol="AAPL", side=OrderSide.BUY).validate()
    with pytest.raises(ValueError, match="exactly one"):
        OrderRequest(
            symbol="AAPL", side=OrderSide.BUY, qty=Decimal("1"), notional=Decimal("1")
        ).validate()


def test_order_request_rejects_nonpositive_size() -> None:
    with pytest.raises(ValueError, match="positive"):
        OrderRequest(symbol="AAPL", side=OrderSide.BUY, qty=Decimal("0")).validate()


def test_limit_order_requires_price() -> None:
    with pytest.raises(ValueError, match="limit_price"):
        OrderRequest(
            symbol="AAPL", side=OrderSide.BUY, type=OrderType.LIMIT, qty=Decimal("1")
        ).validate()


def test_notional_must_be_market() -> None:
    with pytest.raises(ValueError, match="notional"):
        OrderRequest(
            symbol="AAPL",
            side=OrderSide.BUY,
            type=OrderType.LIMIT,
            notional=Decimal("5"),
            limit_price=Decimal("100"),
        ).validate()


def test_valid_market_order_passes() -> None:
    OrderRequest(symbol="AAPL", side=OrderSide.BUY, notional=Decimal("1")).validate()


def test_unknown_order_status_is_forgiving() -> None:
    assert OrderStatus("something-brand-new") is OrderStatus.NEW


def test_order_is_open_flag() -> None:
    def make(status: OrderStatus) -> Order:
        return Order(
            id="1",
            client_order_id="c",
            symbol="AAPL",
            side=OrderSide.BUY,
            type=OrderType.MARKET,
            time_in_force=TimeInForce.DAY,
            status=status,
            qty=Decimal("1"),
            notional=None,
            filled_qty=Decimal("0"),
            limit_price=None,
            filled_avg_price=None,
            created_at=None,
            submitted_at=None,
            filled_at=None,
        )

    assert make(OrderStatus.NEW).is_open is True
    assert make(OrderStatus.FILLED).is_open is False
    assert make(OrderStatus.CANCELED).is_open is False
