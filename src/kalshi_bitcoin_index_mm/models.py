from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ContractType(str, Enum):
    ABOVE = "above"
    BELOW = "below"
    BETWEEN = "between"
    UP_DOWN = "up_down"


@dataclass(slots=True)
class Contract:
    ticker: str
    contract_type: ContractType
    yes_bid: float
    yes_ask: float
    lower: float | None = None
    upper: float | None = None
    expiry_minutes: float = 60.0
    depth: float = 1.0

    @property
    def mid(self) -> float:
        return (self.yes_bid + self.yes_ask) / 2.0


@dataclass(slots=True)
class IndexSnapshot:
    level: float
    dispersion: float
    confidence: float


@dataclass(slots=True)
class MomentumState:
    short_momentum: float
    long_momentum: float
    rolling_vol: float
    z_score: float


@dataclass(slots=True)
class InventoryState:
    yes_inventory: float = 0.0
    no_inventory: float = 0.0
    realized_pnl: float = 0.0
    daily_loss: float = 0.0
    open_orders: int = 0

    @property
    def net_yes(self) -> float:
        return self.yes_inventory - self.no_inventory


@dataclass(slots=True)
class Quote:
    ticker: str
    side: str
    price: float
    size: float
    reason: str


@dataclass(slots=True)
class QuotePlan:
    status: str
    fair_yes: float
    quotes: list[Quote]
    reason: str
