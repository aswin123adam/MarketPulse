"""Join cleaning, scoring, ranking, and the session withhold."""

from __future__ import annotations

from datetime import datetime

from sentiment.clean import prepare
from sentiment.lexicon import DEFAULT_LEXICON, Lexicon
from sentiment.rank import decide
from sentiment.records import (
    NewsItem,
    PricePoint,
    Seat,
    WeekResult,
)
from sentiment.score import score_symbols
from sentiment.session import hint


def run(
    items: list[NewsItem],
    seats: list[Seat],
    *,
    as_of: datetime,
    prior_labels: dict[str, str] | None = None,
    earnings: dict | None = None,
    prices: list[PricePoint] | None = None,
    round_trip_bps: dict[str, float] | None = None,
    lexicon: Lexicon = DEFAULT_LEXICON,
) -> WeekResult:
    """Score one decision time. Labels are research signals, not advice."""
    if as_of.tzinfo is None:
        raise ValueError("as_of needs a timezone")
    accepted, refusals = prepare(items, as_of)
    symbols = {symbol for seat in seats for symbol in (seat.leader, seat.underdog)}
    scores = score_symbols(accepted, symbols, as_of, lexicon)
    labels = decide(
        seats,
        scores,
        as_of=as_of,
        prior_labels=dict(prior_labels or {}),
        earnings=dict(earnings or {}),
        prices=list(prices or []),
        round_trip_bps=round_trip_bps,
    )
    session = hint(accepted, list(prices or []), as_of)
    return WeekResult(
        as_of=as_of,
        labels=tuple(labels),
        session=session,
        accepted=len(accepted),
        refusals=tuple(sorted(refusals.items())),
    )


def roll(
    items: list[NewsItem],
    seats: list[Seat],
    clocks: list[datetime],
    *,
    prior_labels: dict[str, str] | None = None,
    earnings: dict | None = None,
    prices: list[PricePoint] | None = None,
    round_trip_bps: dict[str, float] | None = None,
    lexicon: Lexicon = DEFAULT_LEXICON,
) -> list[WeekResult]:
    """Run clocks in order. Each week's labels are the next week's prior."""
    prior = dict(prior_labels or {})
    results: list[WeekResult] = []
    for as_of in clocks:
        result = run(
            items,
            seats,
            as_of=as_of,
            prior_labels=prior,
            earnings=earnings,
            prices=prices,
            round_trip_bps=round_trip_bps,
            lexicon=lexicon,
        )
        prior = {label.symbol: label.label for label in result.labels}
        results.append(result)
    return results
