"""Session hints. The open and the close are withheld."""

from __future__ import annotations

from datetime import datetime, timedelta

from sentiment.records import NewsItem, PricePoint, SessionHint
from sentiment.spec import ALREADY_RAN_RETURN, MONITOR_SECONDS, SESSION_ACTION

_NOTE = "The open and the close stay withheld. This is not a trade."
_MONITOR = (
    "The open and the close stay withheld. A fresh wire is on the monitoring log only."
)


def hint(
    items: list[NewsItem], prices: list[PricePoint], as_of: datetime
) -> SessionHint:
    fresh = _fresh_and_unmoved(items, prices, as_of)
    return SessionHint(
        action=SESSION_ACTION,
        monitor=fresh,
        note=_MONITOR if fresh else _NOTE,
    )


def _fresh_and_unmoved(
    items: list[NewsItem], prices: list[PricePoint], as_of: datetime
) -> bool:
    window_start = as_of - timedelta(seconds=MONITOR_SECONDS)
    for item in items:
        if item.source != "wire" or item.received_at < window_start:
            continue
        if not prices:
            return True
        symbol = item.symbols[0]
        now = _close_at_or_before(symbol, prices, as_of)
        then = _close_at_or_before(symbol, prices, item.received_at)
        if now is None or then is None or then <= 0:
            return True
        if abs(now / then - 1) < ALREADY_RAN_RETURN:
            return True
    return False


def _close_at_or_before(
    symbol: str, prices: list[PricePoint], moment: datetime
) -> float | None:
    chosen: PricePoint | None = None
    for point in prices:
        if point.symbol != symbol or point.at > moment:
            continue
        if chosen is None or point.at > chosen.at:
            chosen = point
    if chosen is None:
        return None
    return chosen.close
