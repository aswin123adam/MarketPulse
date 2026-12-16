"""Turn symbol scores into buy, sell, or hold for each sector pair."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import numpy as np

from sentiment.records import NameLabel, PricePoint, Seat, SymbolScore
from sentiment.spec import (
    ALREADY_RAN_RETURN,
    EARNINGS_DAYS_AFTER,
    EARNINGS_DAYS_BEFORE,
    ENTRY_TAIL_PERCENT,
    FORMATION_DAYS,
    MAX_ROUND_TRIP_BPS,
    MIN_PAIRS,
)


def decide(
    seats: list[Seat],
    scores: dict[str, SymbolScore],
    *,
    as_of: datetime,
    prior_labels: dict[str, str],
    earnings: dict[str, date],
    prices: list[PricePoint],
    round_trip_bps: dict[str, float] | None,
) -> tuple[NameLabel, ...]:
    _validate(seats, prior_labels)
    bilateral = [seat for seat in seats if _both_scored(seat, scores)]
    ranked = sorted(
        bilateral,
        key=lambda seat: (-_gap(seat, scores), -_pair_evidence(seat, scores), seat.sector),
    )
    entry: set[str] = set()
    if len(ranked) >= MIN_PAIRS:
        count = _entry_count(len(ranked))
        entry = {seat.sector for seat in ranked[:count]}
    median = _median([_gap(seat, scores) for seat in ranked]) if ranked else 0.0
    labels: list[NameLabel] = []
    for seat in seats:
        labels.extend(
            _label_pair(
                seat,
                scores,
                as_of=as_of,
                prior_labels=prior_labels,
                earnings=earnings,
                prices=prices,
                round_trip_bps=round_trip_bps,
                in_entry=seat.sector in entry,
                median=median,
                cross_section_ready=len(ranked) >= MIN_PAIRS,
            )
        )
    return tuple(labels)


def _label_pair(
    seat: Seat,
    scores: dict[str, SymbolScore],
    *,
    as_of: datetime,
    prior_labels: dict[str, str],
    earnings: dict[str, date],
    prices: list[PricePoint],
    round_trip_bps: dict[str, float] | None,
    in_entry: bool,
    median: float,
    cross_section_ready: bool,
) -> list[NameLabel]:
    leader = scores[seat.leader]
    underdog = scores[seat.underdog]
    prior_leader = prior_labels.get(seat.leader, "hold")
    prior_underdog = prior_labels.get(seat.underdog, "hold")
    if leader.value is None or underdog.value is None:
        return _holds(seat, leader, underdog, ("no_bilateral_evidence",))
    if not cross_section_ready:
        return _holds(seat, leader, underdog, ("cross_section_too_small",))
    proposed = _sides(leader.value, underdog.value)
    if proposed is None:
        return _holds(seat, leader, underdog, ("flat_gap",))
    state = _pair_state(prior_leader, prior_underdog)
    gap = abs(leader.value - underdog.value)
    active = in_entry or (state == "open" and gap > median)
    if not active:
        reason = "exited_through_median" if state == "open" else "outside_tail"
        return _holds(seat, leader, underdog, (reason,))
    if state == "broken":
        return _holds(seat, leader, underdog, ("prior_pair_broken",))
    if state == "open" and (proposed[0] != prior_leader or proposed[1] != prior_underdog):
        return _holds(seat, leader, underdog, ("pass_through_hold",))
    blocked = _block_reason(
        seat,
        proposed,
        as_of=as_of,
        earnings=earnings,
        prices=prices,
        round_trip_bps=round_trip_bps,
    )
    if blocked is not None:
        return _holds(seat, leader, underdog, (blocked,))
    reason = "entry" if state == "flat" else "continue"
    return [
        _named(seat, "leader", seat.leader, leader, proposed[0], (reason,)),
        _named(seat, "underdog", seat.underdog, underdog, proposed[1], (reason,)),
    ]


def _block_reason(
    seat: Seat,
    proposed: tuple[str, str],
    *,
    as_of: datetime,
    earnings: dict[str, date],
    prices: list[PricePoint],
    round_trip_bps: dict[str, float] | None,
) -> str | None:
    for symbol in (seat.leader, seat.underdog):
        announcement = earnings.get(symbol)
        if announcement is not None and _in_blackout(as_of.date(), announcement):
            return "earnings_blackout"
    if round_trip_bps is not None:
        for symbol in (seat.leader, seat.underdog):
            cost = round_trip_bps.get(symbol)
            if cost is None or cost >= MAX_ROUND_TRIP_BPS:
                return "round_trip_cost"
    buy_symbol = seat.leader if proposed[0] == "buy" else seat.underdog
    if _already_ran(buy_symbol, prices, as_of):
        return "price_already_ran"
    return None


def _already_ran(symbol: str, prices: list[PricePoint], as_of: datetime) -> bool:
    if not prices:
        return False
    now = _price_at_or_before(symbol, prices, as_of)
    then = _price_at_or_before(symbol, prices, as_of - timedelta(days=FORMATION_DAYS))
    if now is None or then is None or then <= 0:
        return False
    return now / then - 1 >= ALREADY_RAN_RETURN


def _price_at_or_before(
    symbol: str, prices: list[PricePoint], moment: datetime
) -> float | None:
    chosen: PricePoint | None = None
    for point in prices:
        if point.symbol != symbol or point.at > moment:
            continue
        if point.at.tzinfo is None:
            raise ValueError(f"price for {symbol} has no timezone")
        if chosen is None or point.at > chosen.at:
            chosen = point
    if chosen is None:
        return None
    return chosen.close


def _in_blackout(day: date, announcement: date) -> bool:
    start = _shift_weekdays(announcement, -EARNINGS_DAYS_BEFORE)
    end = _shift_weekdays(announcement, EARNINGS_DAYS_AFTER)
    return start <= day <= end


def _shift_weekdays(day: date, steps: int) -> date:
    cursor = day
    remaining = abs(steps)
    direction = 1 if steps >= 0 else -1
    while remaining:
        cursor += timedelta(days=direction)
        if cursor.weekday() < 5:
            remaining -= 1
    return cursor


def _holds(
    seat: Seat,
    leader: SymbolScore,
    underdog: SymbolScore,
    reasons: tuple[str, ...],
) -> list[NameLabel]:
    return [
        _named(seat, "leader", seat.leader, leader, "hold", reasons),
        _named(seat, "underdog", seat.underdog, underdog, "hold", reasons),
    ]


def _named(
    seat: Seat,
    role: str,
    symbol: str,
    score: SymbolScore,
    label: str,
    reasons: tuple[str, ...],
) -> NameLabel:
    return NameLabel(
        symbol=symbol,
        sector=seat.sector,
        role=role,
        score=score.value,
        evidence=score.evidence,
        label=label,
        reasons=reasons,
    )


def _both_scored(seat: Seat, scores: dict[str, SymbolScore]) -> bool:
    return scores[seat.leader].value is not None and scores[seat.underdog].value is not None


def _gap(seat: Seat, scores: dict[str, SymbolScore]) -> float:
    leader = scores[seat.leader].value
    underdog = scores[seat.underdog].value
    if leader is None or underdog is None:
        return 0.0
    return abs(leader - underdog)


def _pair_evidence(seat: Seat, scores: dict[str, SymbolScore]) -> float:
    return scores[seat.leader].evidence + scores[seat.underdog].evidence


def _sides(leader: float, underdog: float) -> tuple[str, str] | None:
    if leader > underdog:
        return ("buy", "sell")
    if leader < underdog:
        return ("sell", "buy")
    return None


def _pair_state(leader: str, underdog: str) -> str:
    if leader == "hold" and underdog == "hold":
        return "flat"
    if {leader, underdog} == {"buy", "sell"}:
        return "open"
    return "broken"


def _entry_count(pairs: int) -> int:
    return max(1, (pairs * ENTRY_TAIL_PERCENT + 50) // 100)


def _median(values: list[float]) -> float:
    return float(np.median(np.asarray(values, dtype=np.float64)))


def _validate(seats: list[Seat], prior_labels: dict[str, str]) -> None:
    sectors: set[str] = set()
    symbols: set[str] = set()
    for seat in seats:
        if seat.sector in sectors:
            raise ValueError(f"duplicate sector {seat.sector}")
        if seat.leader == seat.underdog:
            raise ValueError(f"{seat.sector} lists the same symbol on both seats")
        if seat.leader in symbols or seat.underdog in symbols:
            raise ValueError(f"{seat.sector} reuses a symbol")
        sectors.add(seat.sector)
        symbols.add(seat.leader)
        symbols.add(seat.underdog)
    for symbol, label in prior_labels.items():
        if label not in {"buy", "sell", "hold"}:
            raise ValueError(f"prior label for {symbol} must be buy, sell, or hold")
