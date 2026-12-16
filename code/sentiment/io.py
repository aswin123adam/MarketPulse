"""JSON bundle in, JSON result out."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path

from sentiment.records import Bundle, NewsItem, PricePoint, Seat, WeekResult


def load_bundle(path: Path, seats_path: Path | None = None) -> Bundle:
    payload = json.loads(path.read_text(encoding="utf-8"))
    seats_payload = payload.get("seats")
    if seats_payload is None:
        if seats_path is None:
            raise ValueError("bundle has no seats; pass --seats")
        seats_payload = json.loads(seats_path.read_text(encoding="utf-8"))
    costs = payload.get("round_trip_bps")
    return Bundle(
        as_of=_moment(payload["as_of"]),
        items=tuple(_item(row) for row in payload.get("items", [])),
        seats=tuple(_seats(seats_payload)),
        prior_labels=dict(payload.get("prior_labels", {})),
        earnings={
            symbol: date.fromisoformat(value)
            for symbol, value in payload.get("earnings", {}).items()
        },
        prices=tuple(_price(row) for row in payload.get("prices", [])),
        round_trip_bps=None if costs is None else {key: float(value) for key, value in costs.items()},
    )


def load_marketpulse_seats(path: Path) -> list[Seat]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return list(_seats(payload))


def dump_result(result: WeekResult) -> str:
    return json.dumps(_result(result), indent=2)


def _seats(payload: dict | list) -> list[Seat]:
    rows = payload["fields"] if isinstance(payload, dict) and "fields" in payload else payload
    seats: list[Seat] = []
    for row in rows:
        leader = row["leader"]
        underdog = row["underdog"]
        seats.append(
            Seat(
                sector=row["sector"],
                leader=leader["symbol"] if isinstance(leader, dict) else leader,
                underdog=underdog["symbol"] if isinstance(underdog, dict) else underdog,
            )
        )
    return seats


def _item(row: dict) -> NewsItem:
    return NewsItem(
        item_id=str(row["item_id"]),
        received_at=_moment(row["received_at"]),
        text=str(row.get("text", "")),
        symbols=tuple(row.get("symbols", [])),
        relevance=float(row.get("relevance", 0)),
        source=str(row.get("source", "")),
        precision=str(row.get("precision", "timestamp")),
    )


def _price(row: dict) -> PricePoint:
    return PricePoint(symbol=row["symbol"], at=_moment(row["at"]), close=float(row["close"]))


def _moment(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _result(result: WeekResult) -> dict:
    return {
        "as_of": _iso(result.as_of),
        "accepted": result.accepted,
        "refusals": {name: count for name, count in result.refusals},
        "session": {
            "action": result.session.action,
            "monitor": result.session.monitor,
            "note": result.session.note,
        },
        "labels": [
            {
                "symbol": label.symbol,
                "sector": label.sector,
                "role": label.role,
                "score": label.score,
                "evidence": label.evidence,
                "label": label.label,
                "reasons": list(label.reasons),
            }
            for label in result.labels
        ],
    }


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
