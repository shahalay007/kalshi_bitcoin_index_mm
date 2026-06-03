from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from kalshi_bitcoin_index_mm.index_replication import replicate_index
from kalshi_bitcoin_index_mm.models import Contract, ContractType, InventoryState
from kalshi_bitcoin_index_mm.momentum import momentum_state
from kalshi_bitcoin_index_mm.quoting import build_quote_plan
from kalshi_bitcoin_index_mm.risk import RiskConfig


def sample_contracts() -> list[Contract]:
    return [
        Contract("KXBTC-ABOVE-100K", ContractType.ABOVE, 0.47, 0.50, lower=100000, depth=1.8, expiry_minutes=90),
        Contract("KXBTC-BELOW-100K", ContractType.BELOW, 0.50, 0.53, upper=100000, depth=1.8, expiry_minutes=90),
        Contract("KXBTC-BETWEEN-98K-102K", ContractType.BETWEEN, 0.54, 0.58, lower=98000, upper=102000, depth=1.2, expiry_minutes=90),
    ]


def main() -> None:
    anchor = 100250.0
    contracts = sample_contracts()
    index = replicate_index(contracts, anchor)
    levels = [
        99600, 99750, 99820, 99910, 100000, 100080, 100120, 100160,
        100190, 100230, 100250, 100280,
    ]
    momentum = momentum_state(levels, short_span=3, long_span=8, vol_window=12)
    inventory = InventoryState(yes_inventory=8, no_inventory=3, daily_loss=0, open_orders=2)
    cfg = RiskConfig(max_inventory=50, max_order_size=5)
    plan = build_quote_plan(contracts[0], index, momentum, inventory, cfg)
    print(json.dumps({
        "synthetic_index": asdict(index),
        "momentum": asdict(momentum),
        "inventory": asdict(inventory),
        "quote_plan": {
            "status": plan.status,
            "fair_yes": plan.fair_yes,
            "reason": plan.reason,
            "quotes": [asdict(q) for q in plan.quotes],
        },
    }, indent=2))


if __name__ == "__main__":
    main()
