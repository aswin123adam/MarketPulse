"""Investment profiles are parameters, not separate pipelines."""

from __future__ import annotations

from dataclasses import dataclass

from marketpulse.spec import BARS_PER_DAY, DECISION_DAYS, INTERVAL_SECONDS, WARMUP_DAYS


@dataclass(frozen=True)
class Profile:
    name: str
    interval: str
    lookback_bars: int
    threshold: float
    allow_short: bool
    eod_hour: int
    description: str

    def history_bars(self) -> int:
        return (DECISION_DAYS + WARMUP_DAYS) * BARS_PER_DAY[self.interval]


PROFILES: dict[str, Profile] = {
    "day_trade": Profile(
        name="day_trade",
        interval="1h",
        lookback_bars=24,
        threshold=0.01,
        allow_short=True,
        eod_hour=23,
        description="Day trading: 24-hour momentum, long or short.",
    ),
    "cfd": Profile(
        name="cfd",
        interval="6h",
        lookback_bars=20,
        threshold=0.02,
        allow_short=True,
        eod_hour=18,
        description="CFD-style horizon: 5-day momentum, long or short. Not a CFD contract.",
    ),
    "long_hold": Profile(
        name="long_hold",
        interval="1d",
        lookback_bars=30,
        threshold=0.05,
        allow_short=False,
        eod_hour=0,
        description="Long-term hold: 30-day momentum, long or flat.",
    ),
}

PROFILE_ORDER = ("day_trade", "cfd", "long_hold")


def method_snapshot() -> dict:
    snapshot = {}
    for name in PROFILE_ORDER:
        profile = PROFILES[name]
        snapshot[name] = {
            "interval": profile.interval,
            "lookback_bars": profile.lookback_bars,
            "threshold": profile.threshold,
            "allow_short": profile.allow_short,
            "eod_hour": profile.eod_hour,
            "history_bars": profile.history_bars(),
            "description": profile.description,
        }
    return snapshot


def _check_profiles() -> None:
    hold = PROFILES["long_hold"]
    if hold.interval != "1d" or hold.lookback_bars != WARMUP_DAYS:
        raise RuntimeError("Warmup days must equal the long-hold lookback.")
    warmup_seconds = WARMUP_DAYS * INTERVAL_SECONDS["1d"]
    for profile in PROFILES.values():
        span = profile.lookback_bars * INTERVAL_SECONDS[profile.interval]
        if span > warmup_seconds:
            raise RuntimeError(f"{profile.name} lookback is longer than the warmup window.")
        if profile.interval not in INTERVAL_SECONDS:
            raise RuntimeError(f"{profile.name} uses an unsupported interval.")


_check_profiles()
