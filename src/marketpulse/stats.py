"""Small statistical helpers. No third-party packages."""

from __future__ import annotations

import math


def pearson(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    if n != len(ys) or n < 3:
        return None
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    dx = [value - mean_x for value in xs]
    dy = [value - mean_y for value in ys]
    numerator = sum(a * b for a, b in zip(dx, dy))
    denom_x = math.sqrt(sum(a * a for a in dx))
    denom_y = math.sqrt(sum(b * b for b in dy))
    if denom_x == 0 or denom_y == 0:
        return None
    return numerator / (denom_x * denom_y)


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n <= 0:
        raise ValueError("n must be positive")
    phat = successes / n
    z2 = z * z
    denom = 1 + z2 / n
    center = (phat + z2 / (2 * n)) / denom
    margin = z * math.sqrt((phat * (1 - phat) + z2 / (4 * n)) / n) / denom
    return max(0.0, center - margin), min(1.0, center + margin)


def binomial_sf_ge(k: int, n: int, p: float = 0.5) -> float:
    """One-sided P(X >= k) for X ~ Binomial(n, p)."""
    if n < 0 or k < 0:
        raise ValueError("n and k must be non-negative")
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    log_p = math.log(p)
    log_q = math.log(1.0 - p)
    logs = []
    for i in range(k, n + 1):
        log_choose = math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
        logs.append(log_choose + i * log_p + (n - i) * log_q)
    max_log = max(logs)
    total = math.exp(max_log) * sum(math.exp(value - max_log) for value in logs)
    if total < 0:
        return 0.0
    if total > 1:
        return 1.0
    return total
