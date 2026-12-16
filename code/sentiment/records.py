"""Records that cross the sentiment pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class NewsItem:
    """One story as it could have been read at received_at."""

    item_id: str
    received_at: datetime
    text: str
    symbols: tuple[str, ...]
    relevance: float
    source: str
    precision: str = "timestamp"


@dataclass(frozen=True)
class Seat:
    sector: str
    leader: str
    underdog: str


@dataclass(frozen=True)
class PricePoint:
    symbol: str
    at: datetime
    close: float


@dataclass(frozen=True)
class SymbolScore:
    value: float | None
    evidence: float


@dataclass(frozen=True)
class NameLabel:
    symbol: str
    sector: str
    role: str
    score: float | None
    evidence: float
    label: str
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class SessionHint:
    action: str
    monitor: bool
    note: str


@dataclass(frozen=True)
class WeekResult:
    as_of: datetime
    labels: tuple[NameLabel, ...]
    session: SessionHint
    accepted: int
    refusals: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class Bundle:
    as_of: datetime
    items: tuple[NewsItem, ...]
    seats: tuple[Seat, ...]
    prior_labels: dict[str, str]
    earnings: dict[str, date]
    prices: tuple[PricePoint, ...]
    round_trip_bps: dict[str, float] | None
