from __future__ import annotations

from dataclasses import dataclass

from .models import Contract, InventoryState, MomentumState


@dataclass(slots=True)
class RiskConfig:
    max_inventory: float = 50.0
    max_order_size: float = 5.0
    max_daily_loss: float = 100.0
    max_open_orders: int = 20
    expiry_cutoff_minutes: float = 5.0
    stale_index_confidence: float = 0.1
    max_z_for_full_size: float = 1.5
    max_z_abs: float = 4.0


def halt_reason(
    contract: Contract,
    inventory: InventoryState,
    index_confidence: float,
    cfg: RiskConfig,
) -> str | None:
    if inventory.daily_loss >= cfg.max_daily_loss:
        return "daily loss limit reached"
    if abs(inventory.net_yes) >= cfg.max_inventory:
        return "inventory limit reached"
    if inventory.open_orders >= cfg.max_open_orders:
        return "open order limit reached"
    if contract.expiry_minutes <= cfg.expiry_cutoff_minutes:
        return "too close to expiry"
    if index_confidence < cfg.stale_index_confidence:
        return "low index replication confidence"
    return None


def size_multiplier(momentum: MomentumState, inventory: InventoryState, cfg: RiskConfig) -> float:
    z_mult = max(0.15, 1.0 - max(0.0, abs(momentum.z_score) - cfg.max_z_for_full_size) / cfg.max_z_abs)
    inv_mult = max(0.1, 1.0 - abs(inventory.net_yes) / max(cfg.max_inventory, 1.0))
    return min(1.0, z_mult * inv_mult)


def risk_widening(momentum: MomentumState, contract: Contract) -> float:
    z_component = min(abs(momentum.z_score), 4.0) * 0.003
    expiry_component = 0.01 if contract.expiry_minutes < 15 else 0.0
    book_component = max(0.0, (contract.yes_ask - contract.yes_bid) - 0.03) * 0.5
    return z_component + expiry_component + book_component
