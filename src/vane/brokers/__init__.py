"""Broker layer: a vendor-neutral interface and its implementations."""

from __future__ import annotations

from vane.brokers.base import (
    Account,
    Broker,
    MarketClock,
    Order,
    OrderRequest,
    OrderSide,
    OrderStatus,
    OrderType,
    Position,
    TimeInForce,
)
from vane.config import Settings, get_settings

__all__ = [
    "Account",
    "Broker",
    "MarketClock",
    "Order",
    "OrderRequest",
    "OrderSide",
    "OrderStatus",
    "OrderType",
    "Position",
    "TimeInForce",
    "build_broker",
]


def build_broker(settings: Settings | None = None) -> Broker:
    settings = settings or get_settings()
    from vane.brokers.alpaca import AlpacaBroker

    return AlpacaBroker(
        api_key=settings.alpaca_api_key.get_secret_value(),
        secret_key=settings.alpaca_secret_key.get_secret_value(),
        paper=settings.alpaca_paper,
    )
