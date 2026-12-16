"""Drop stories that cannot enter a point-in-time fundamental score."""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta

from sentiment.records import NewsItem
from sentiment.spec import (
    DUPLICATE_COSINE,
    DUPLICATE_TRADING_DAYS,
    RELEVANCE_MIN,
    SOURCE_WEIGHTS,
)


def prepare(
    items: list[NewsItem], as_of: datetime
) -> tuple[list[NewsItem], dict[str, int]]:
    """Keep stories that were readable at as_of and were not repeats."""
    refusals: dict[str, int] = {}
    available: list[NewsItem] = []
    for item in items:
        reason = _static_refusal(item)
        if reason is not None:
            refusals[reason] = refusals.get(reason, 0) + 1
            continue
        if item.received_at > as_of:
            continue
        available.append(item)
    available.sort(key=lambda item: (item.received_at, item.item_id))
    accepted: list[NewsItem] = []
    seen_ids: set[str] = set()
    for item in available:
        if item.item_id in seen_ids:
            refusals["duplicate_id"] = refusals.get("duplicate_id", 0) + 1
            continue
        symbol = item.symbols[0]
        if _is_repeat(item, symbol, accepted):
            refusals["duplicate_story"] = refusals.get("duplicate_story", 0) + 1
            continue
        seen_ids.add(item.item_id)
        accepted.append(item)
    return accepted, refusals


def _static_refusal(item: NewsItem) -> str | None:
    if not item.item_id.strip():
        return "blank_id"
    if item.received_at.tzinfo is None:
        return "naive_time"
    if item.precision != "timestamp":
        return "date_only"
    if not item.text.strip():
        return "empty_text"
    if item.relevance < 0 or item.relevance > 100:
        return "bad_relevance"
    if len(item.symbols) != 1 or not item.symbols[0].strip():
        return "ambiguous_symbol"
    if item.source == "social":
        return "social_not_in_fundamental_score"
    if item.source not in SOURCE_WEIGHTS:
        return "unknown_source"
    if item.relevance < RELEVANCE_MIN:
        return "low_relevance"
    return None


def _is_repeat(item: NewsItem, symbol: str, accepted: list[NewsItem]) -> bool:
    bag = _bag(item.text)
    item_day = item.received_at.date()
    for earlier in accepted:
        if earlier.symbols[0] != symbol:
            continue
        if _trading_days_between(earlier.received_at.date(), item_day) > DUPLICATE_TRADING_DAYS:
            continue
        if _cosine(bag, _bag(earlier.text)) >= DUPLICATE_COSINE:
            return True
    return False


def _trading_days_between(earlier: date, later: date) -> int:
    if later < earlier:
        return _trading_days_between(later, earlier)
    days = 0
    cursor = earlier
    while cursor < later:
        cursor += timedelta(days=1)
        if cursor.weekday() < 5:
            days += 1
    return days


def _bag(text: str) -> dict[str, int]:
    from sentiment.lexicon import tokenize

    counts: dict[str, int] = {}
    for token in tokenize(text):
        counts[token] = counts.get(token, 0) + 1
    return counts


def _cosine(left: dict[str, int], right: dict[str, int]) -> float:
    if not left or not right:
        return 0.0
    dot = sum(count * right.get(token, 0) for token, count in left.items())
    left_norm = math.sqrt(sum(count * count for count in left.values()))
    right_norm = math.sqrt(sum(count * count for count in right.values()))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)
