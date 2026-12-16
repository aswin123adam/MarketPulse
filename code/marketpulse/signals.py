"""Placeholder momentum signal shared by every profile."""

from __future__ import annotations

from marketpulse.model import Bar


def momentum_by_epoch(bars: list[Bar], lookback: int, step: int) -> dict[int, float]:
    """Close-to-close momentum. A missing bar lookback steps earlier is skipped."""
    closes = {bar.epoch: bar.close for bar in bars}
    gap = lookback * step
    momentum: dict[int, float] = {}
    for epoch, close in closes.items():
        previous = closes.get(epoch - gap)
        if previous is None or previous == 0:
            continue
        momentum[epoch] = close / previous - 1.0
    return momentum


def one_bar_returns(bars: list[Bar], step: int) -> dict[int, float]:
    return momentum_by_epoch(bars, lookback=1, step=step)


def sign_of(momentum: float) -> str:
    if momentum > 0:
        return "positive"
    if momentum < 0:
        return "negative"
    return "zero"


def action_of(momentum: float, threshold: float, allow_short: bool) -> str:
    if momentum > threshold:
        return "long"
    if allow_short and momentum < -threshold:
        return "short"
    return "flat"
