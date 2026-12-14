"""Normalized bars and exchange payload parsers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from marketpulse.spec import INTERVAL_SECONDS


@dataclass(frozen=True)
class Bar:
    source: str
    interval: str
    epoch: int
    open: float
    high: float
    low: float
    close: float
    volume: float

    @property
    def open_time(self) -> datetime:
        return datetime.fromtimestamp(self.epoch, timezone.utc)


def iso_z(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_valid_ohlc(open_: float, high: float, low: float, close: float) -> bool:
    if min(open_, high, low, close) <= 0:
        return False
    if high + 1e-6 < max(open_, close, low):
        return False
    if low - 1e-6 > min(open_, close, high):
        return False
    return True


def empty_parse_stats() -> dict:
    return {
        "rows": 0,
        "invalid": 0,
        "off_grid": 0,
        "conflicts": 0,
        "duplicates": 0,
        "unclosed": 0,
    }


def quality_from_stats(stats: dict, n_closed: int) -> dict:
    rows = stats["rows"]

    def rate(count: int) -> float | None:
        if rows <= 0:
            return None
        return count / rows

    return {
        "rows": rows,
        "invalid": stats["invalid"],
        "invalid_rate": rate(stats["invalid"]),
        "off_grid": stats["off_grid"],
        "off_grid_rate": rate(stats["off_grid"]),
        "conflicts": stats["conflicts"],
        "conflict_rate": rate(stats["conflicts"]),
        "duplicates": stats["duplicates"],
        "unclosed": stats["unclosed"],
        "n_closed": n_closed,
    }


def _absorb(
    chosen: dict[int, Bar],
    stats: dict,
    *,
    source: str,
    interval: str,
    epoch: int,
    open_: float,
    high: float,
    low: float,
    close: float,
    volume: float,
    step: int,
    as_of: datetime,
) -> None:
    if not is_valid_ohlc(open_, high, low, close):
        stats["invalid"] += 1
        return
    if epoch % step != 0:
        stats["off_grid"] += 1
        return
    open_time = datetime.fromtimestamp(epoch, timezone.utc)
    if open_time + timedelta(seconds=step) > as_of:
        stats["unclosed"] += 1
        return
    bar = Bar(source, interval, epoch, open_, high, low, close, volume)
    previous = chosen.get(epoch)
    if previous is not None:
        stats["duplicates"] += 1
        if abs(previous.close - close) / close > 1e-8:
            stats["conflicts"] += 1
        return
    chosen[epoch] = bar


def parse_binance_pages(pages: list, interval: str, as_of: datetime) -> tuple[list[Bar], dict]:
    """Parse Binance kline pages. The first copy of a timestamp wins."""
    step = INTERVAL_SECONDS[interval]
    stats = empty_parse_stats()
    chosen: dict[int, Bar] = {}
    for page in pages:
        if not isinstance(page, list):
            raise ValueError("Binance page is not a list of klines.")
        for row in page:
            stats["rows"] += 1
            try:
                epoch = int(row[0]) // 1000
                open_ = float(row[1])
                high = float(row[2])
                low = float(row[3])
                close = float(row[4])
                volume = float(row[5])
            except (TypeError, ValueError, IndexError):
                stats["invalid"] += 1
                continue
            _absorb(
                chosen,
                stats,
                source="binance",
                interval=interval,
                epoch=epoch,
                open_=open_,
                high=high,
                low=low,
                close=close,
                volume=volume,
                step=step,
                as_of=as_of,
            )
    bars = [chosen[key] for key in sorted(chosen)]
    return bars, stats


def parse_coinbase_pages(pages: list, interval: str, as_of: datetime) -> tuple[list[Bar], dict]:
    """Parse Coinbase candle pages. Row order is time, low, high, open, close, volume."""
    step = INTERVAL_SECONDS[interval]
    stats = empty_parse_stats()
    chosen: dict[int, Bar] = {}
    for page in pages:
        if not isinstance(page, list):
            raise ValueError("Coinbase page is not a list of candles.")
        for row in page:
            stats["rows"] += 1
            try:
                epoch = int(row[0])
                low = float(row[1])
                high = float(row[2])
                open_ = float(row[3])
                close = float(row[4])
                volume = float(row[5])
            except (TypeError, ValueError, IndexError):
                stats["invalid"] += 1
                continue
            _absorb(
                chosen,
                stats,
                source="coinbase",
                interval=interval,
                epoch=epoch,
                open_=open_,
                high=high,
                low=low,
                close=close,
                volume=volume,
                step=step,
                as_of=as_of,
            )
    bars = [chosen[key] for key in sorted(chosen)]
    return bars, stats


def take_recent(bars: list[Bar], count: int) -> list[Bar]:
    ordered = sorted(bars, key=lambda bar: bar.epoch)
    if len(ordered) <= count:
        return ordered
    return ordered[-count:]
