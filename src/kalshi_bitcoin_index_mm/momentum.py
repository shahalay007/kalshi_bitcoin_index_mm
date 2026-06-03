from __future__ import annotations

from statistics import pstdev

from .models import MomentumState


def ema(values: list[float], span: int) -> float:
    if not values:
        return 0.0
    alpha = 2.0 / (span + 1.0)
    value = values[0]
    for item in values[1:]:
        value = alpha * item + (1.0 - alpha) * value
    return value


def returns(levels: list[float]) -> list[float]:
    out: list[float] = []
    for prev, cur in zip(levels, levels[1:]):
        if prev > 0:
            out.append((cur - prev) / prev)
    return out


def momentum_state(index_levels: list[float], short_span: int = 6, long_span: int = 48, vol_window: int = 96) -> MomentumState:
    rets = returns(index_levels)
    if not rets:
        return MomentumState(0.0, 0.0, 0.0, 0.0)

    short = ema(rets[-max(short_span * 3, 1):], short_span)
    long = ema(rets[-max(long_span * 3, 1):], long_span)
    vol_sample = rets[-vol_window:]
    vol = pstdev(vol_sample) if len(vol_sample) > 1 else abs(short - long)
    vol = max(vol, 1e-6)
    z = (short - long) / vol
    return MomentumState(short_momentum=short, long_momentum=long, rolling_vol=vol, z_score=z)
