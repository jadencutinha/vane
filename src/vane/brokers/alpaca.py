"""Alpaca implementation of the Broker interface."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide as AlpacaOrderSide
from alpaca.trading.enums import QueryOrderStatus
from alpaca.trading.enums import TimeInForce as AlpacaTimeInForce
from alpaca.trading.requests import (
    GetOrdersRequest,
    LimitOrderRequest,
    MarketOrderRequest,
    StopLimitOrderRequest,
    StopOrderRequest,
)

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
    to_decimal,
)


def _enum_value(value: Any) -> str:
    return value.value if hasattr(value, "value") else str(value)


def _req_decimal(value: Any) -> Decimal:
    return to_decimal(value) or Decimal("0")


class AlpacaBroker(Broker):
    def __init__(self, api_key: str, secret_key: str, paper: bool = True) -> None:
        self._paper = paper
        self._client = TradingClient(api_key, secret_key, paper=paper)

    @property
    def is_paper(self) -> bool:
        return self._paper

    def get_account(self) -> Account:
        a: Any = self._client.get_account()
        return Account(
            id=str(a.id),
            account_number=str(a.account_number),
            status=_enum_value(a.status),
            currency=str(a.currency),
            cash=_req_decimal(a.cash),
            equity=_req_decimal(a.equity),
            last_equity=_req_decimal(a.last_equity),
            buying_power=_req_decimal(a.buying_power),
            long_market_value=_req_decimal(a.long_market_value),
            short_market_value=_req_decimal(a.short_market_value),
            pattern_day_trader=bool(a.pattern_day_trader),
            trading_blocked=bool(a.trading_blocked),
            transfers_blocked=bool(a.transfers_blocked),
            account_blocked=bool(a.account_blocked),
            daytrade_count=int(a.daytrade_count or 0),
            raw=a,
        )

    def get_positions(self) -> list[Position]:
        return [self._map_position(p) for p in self._client.get_all_positions()]

    def get_orders(self, status: str = "open", limit: int = 50) -> list[Order]:
        request = GetOrdersRequest(status=QueryOrderStatus(status), limit=limit)
        orders = self._client.get_orders(filter=request)
        return [self._map_order(o) for o in orders]

    def get_order(self, order_id: str) -> Order:
        return self._map_order(self._client.get_order_by_id(order_id))

    def get_clock(self) -> MarketClock:
        c: Any = self._client.get_clock()
        return MarketClock(
            timestamp=c.timestamp,
            is_open=bool(c.is_open),
            next_open=c.next_open,
            next_close=c.next_close,
        )

    def submit_order(self, request: OrderRequest) -> Order:
        request.validate()
        common: dict[str, Any] = {
            "symbol": request.symbol,
            "side": AlpacaOrderSide(request.side.value),
            "time_in_force": AlpacaTimeInForce(request.time_in_force.value),
        }
        if request.client_order_id:
            common["client_order_id"] = request.client_order_id
        if request.qty is not None:
            common["qty"] = float(request.qty)
        if request.notional is not None:
            common["notional"] = float(request.notional)

        order_data: Any
        if request.type is OrderType.MARKET:
            order_data = MarketOrderRequest(**common)
        elif request.type is OrderType.LIMIT:
            order_data = LimitOrderRequest(limit_price=self._limit(request), **common)
        elif request.type is OrderType.STOP:
            order_data = StopOrderRequest(**common)
        elif request.type is OrderType.STOP_LIMIT:
            order_data = StopLimitOrderRequest(limit_price=self._limit(request), **common)
        else:
            raise ValueError(f"unsupported order type: {request.type}")

        return self._map_order(self._client.submit_order(order_data=order_data))

    def cancel_order(self, order_id: str) -> None:
        self._client.cancel_order_by_id(order_id)

    @staticmethod
    def _limit(request: OrderRequest) -> float:
        if request.limit_price is None:
            raise ValueError(f"{request.type.value} orders require a limit_price")
        return float(request.limit_price)

    @staticmethod
    def _map_position(p: Any) -> Position:
        return Position(
            symbol=str(p.symbol),
            qty=_req_decimal(p.qty),
            side=_enum_value(p.side),
            avg_entry_price=_req_decimal(p.avg_entry_price),
            cost_basis=_req_decimal(p.cost_basis),
            current_price=to_decimal(p.current_price),
            market_value=to_decimal(p.market_value),
            unrealized_pl=to_decimal(p.unrealized_pl),
            unrealized_plpc=to_decimal(p.unrealized_plpc),
            raw=p,
        )

    @staticmethod
    def _map_order(o: Any) -> Order:
        raw_type = o.order_type if hasattr(o, "order_type") else o.type
        return Order(
            id=str(o.id),
            client_order_id=str(o.client_order_id),
            symbol=str(o.symbol),
            side=OrderSide(_enum_value(o.side)),
            type=OrderType(_enum_value(raw_type)),
            time_in_force=TimeInForce(_enum_value(o.time_in_force)),
            status=OrderStatus(_enum_value(o.status)),
            qty=to_decimal(o.qty),
            notional=to_decimal(o.notional),
            filled_qty=_req_decimal(o.filled_qty),
            limit_price=to_decimal(o.limit_price),
            filled_avg_price=to_decimal(o.filled_avg_price),
            created_at=getattr(o, "created_at", None),
            submitted_at=getattr(o, "submitted_at", None),
            filled_at=getattr(o, "filled_at", None),
            raw=o,
        )
