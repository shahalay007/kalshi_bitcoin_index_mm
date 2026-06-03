from __future__ import annotations

from .index_replication import probability_from_index
from .models import Contract, IndexSnapshot, InventoryState, MomentumState, Quote, QuotePlan
from .risk import RiskConfig, halt_reason, risk_widening, size_multiplier


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def z_signal_shift(momentum: MomentumState, max_shift: float = 0.06) -> float:
    # Smoothly maps z-score into a probability skew.
    return _clamp(momentum.z_score / 4.0, -1.0, 1.0) * max_shift


def inventory_shift(inventory: InventoryState, cfg: RiskConfig, max_shift: float = 0.08) -> float:
    return _clamp(inventory.net_yes / max(cfg.max_inventory, 1.0), -1.0, 1.0) * max_shift


def build_quote_plan(
    contract: Contract,
    index: IndexSnapshot,
    momentum: MomentumState,
    inventory: InventoryState,
    cfg: RiskConfig,
) -> QuotePlan:
    reason = halt_reason(contract, inventory, index.confidence, cfg)
    base_fair = probability_from_index(contract, index)
    fair_yes = _clamp(base_fair + z_signal_shift(momentum) - inventory_shift(inventory, cfg), 0.01, 0.99)

    if reason:
        return QuotePlan(status="halt", fair_yes=fair_yes, quotes=[], reason=reason)

    half_spread = max(0.01, (contract.yes_ask - contract.yes_bid) / 2.0)
    widening = risk_widening(momentum, contract)
    bid = _clamp(fair_yes - half_spread - widening, 0.01, 0.99)
    ask = _clamp(fair_yes + half_spread + widening, 0.01, 0.99)

    # Do not cross the current market. Join/improve only when fair value supports it.
    bid = min(bid, contract.yes_ask - 0.001)
    ask = max(ask, contract.yes_bid + 0.001)

    size = cfg.max_order_size * size_multiplier(momentum, inventory, cfg)
    quotes: list[Quote] = []
    if bid > contract.yes_bid and fair_yes - bid > 0.005:
        quotes.append(Quote(contract.ticker, "buy_yes", round(bid, 4), round(size, 2), "passive bid with positive edge"))
    if ask < contract.yes_ask and ask - fair_yes > 0.005:
        quotes.append(Quote(contract.ticker, "sell_yes", round(ask, 4), round(size, 2), "passive ask with positive edge"))

    status = "quote" if quotes else "wait"
    return QuotePlan(status=status, fair_yes=round(fair_yes, 4), quotes=quotes, reason="risk checks passed")
