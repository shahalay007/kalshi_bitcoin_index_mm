from __future__ import annotations

from statistics import fmean

from .models import Contract, ContractType, IndexSnapshot


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def contract_implied_level(contract: Contract, anchor_level: float) -> tuple[float, float]:
    """Return implied BTC level and reliability weight from a Kalshi-style contract.

    This is intentionally model-light. It turns binary prices into level hints:
    - ABOVE contracts pull level above the strike when YES is rich.
    - BELOW contracts pull level below the strike when YES is rich.
    - BETWEEN contracts pull level toward the interval center when YES is rich.
    - UP_DOWN contracts use anchor level and directional drift only.
    """
    p = _clamp(contract.mid, 0.01, 0.99)
    spread = max(0.001, contract.yes_ask - contract.yes_bid)
    depth_weight = max(0.1, min(2.0, contract.depth))
    spread_weight = _clamp(0.05 / spread, 0.2, 3.0)
    weight = depth_weight * spread_weight

    if contract.contract_type == ContractType.ABOVE and contract.lower is not None:
        # Price above 0.5 implies the index likely sits above strike.
        level = contract.lower + (p - 0.5) * 2.0 * max(anchor_level * 0.02, 500.0)
        return level, weight

    if contract.contract_type == ContractType.BELOW:
        strike = contract.upper if contract.upper is not None else contract.lower
        if strike is None:
            return anchor_level, 0.0
        level = strike - (p - 0.5) * 2.0 * max(anchor_level * 0.02, 500.0)
        return level, weight

    if contract.contract_type == ContractType.BETWEEN and contract.lower is not None and contract.upper is not None:
        center = (contract.lower + contract.upper) / 2.0
        width = max(1.0, contract.upper - contract.lower)
        level = center + (0.5 - p) * width
        return level, weight * 0.75

    if contract.contract_type == ContractType.UP_DOWN:
        level = anchor_level * (1.0 + (p - 0.5) * 0.01)
        return level, weight * 0.5

    return anchor_level, 0.0


def replicate_index(contracts: list[Contract], anchor_level: float) -> IndexSnapshot:
    hints: list[tuple[float, float]] = [
        contract_implied_level(contract, anchor_level)
        for contract in contracts
    ]
    hints = [(level, weight) for level, weight in hints if weight > 0.0]
    if not hints:
        return IndexSnapshot(level=anchor_level, dispersion=0.0, confidence=0.0)

    total_weight = sum(weight for _, weight in hints)
    level = sum(level * weight for level, weight in hints) / total_weight
    abs_devs = [abs(level_hint - level) for level_hint, _ in hints]
    dispersion = fmean(abs_devs) if abs_devs else 0.0
    confidence = _clamp(total_weight / (len(contracts) * 2.0), 0.0, 1.0)
    return IndexSnapshot(level=level, dispersion=dispersion, confidence=confidence)


def probability_from_index(contract: Contract, index: IndexSnapshot) -> float:
    sigma = max(index.dispersion, index.level * 0.005, 250.0)

    if contract.contract_type == ContractType.ABOVE and contract.lower is not None:
        distance = (index.level - contract.lower) / sigma
        return _logistic(distance)

    if contract.contract_type == ContractType.BELOW:
        strike = contract.upper if contract.upper is not None else contract.lower
        if strike is None:
            return 0.5
        distance = (strike - index.level) / sigma
        return _logistic(distance)

    if contract.contract_type == ContractType.BETWEEN and contract.lower is not None and contract.upper is not None:
        low = _logistic((index.level - contract.lower) / sigma)
        high = _logistic((index.level - contract.upper) / sigma)
        return _clamp(low - high, 0.01, 0.99)

    return 0.5


def _logistic(x: float) -> float:
    x = _clamp(x, -20.0, 20.0)
    return 1.0 / (1.0 + pow(2.718281828, -x))
