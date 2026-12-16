"""Decay accepted stories into one signed score per symbol."""

from __future__ import annotations

from datetime import datetime

import numpy as np

from sentiment.lexicon import DEFAULT_LEXICON, Lexicon
from sentiment.records import NewsItem, SymbolScore
from sentiment.spec import (
    CONFIDENCE_HITS,
    EVIDENCE_FLOOR,
    HALF_LIFE_SECONDS,
    SOURCE_WEIGHTS,
)


def score_symbols(
    items: list[NewsItem],
    symbols: set[str],
    as_of: datetime,
    lexicon: Lexicon = DEFAULT_LEXICON,
) -> dict[str, SymbolScore]:
    grouped: dict[str, list[tuple[float, float]]] = {symbol: [] for symbol in symbols}
    for item in items:
        symbol = item.symbols[0]
        if symbol not in grouped:
            continue
        part = _contribution(item, as_of, lexicon)
        if part is not None:
            grouped[symbol].append(part)
    return {symbol: _combine(parts) for symbol, parts in grouped.items()}


def _contribution(
    item: NewsItem, as_of: datetime, lexicon: Lexicon
) -> tuple[float, float] | None:
    polarity = lexicon.polarity(item.text)
    if polarity is None:
        return None
    signed, hits = polarity
    age = (as_of - item.received_at).total_seconds()
    if age < 0:
        return None
    confidence = min(1.0, hits / CONFIDENCE_HITS)
    decay = float(np.exp(-np.log(2.0) * age / HALF_LIFE_SECONDS))
    weight = confidence * (item.relevance / 100.0) * SOURCE_WEIGHTS[item.source] * decay
    return signed, weight


def _combine(parts: list[tuple[float, float]]) -> SymbolScore:
    if not parts:
        return SymbolScore(None, 0.0)
    signed = np.asarray([value for value, _weight in parts], dtype=np.float64)
    weights = np.asarray([weight for _value, weight in parts], dtype=np.float64)
    evidence = float(np.sum(weights))
    if evidence < EVIDENCE_FLOOR:
        return SymbolScore(None, evidence)
    return SymbolScore(float(np.dot(signed, weights) / evidence), evidence)
