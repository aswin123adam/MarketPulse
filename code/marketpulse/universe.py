"""Seat each US sector from the current listings.

Leader is the largest market cap. Underdog is the smallest market cap that
still clears the price and dollar-volume floor. Names are not typed in by hand.
"""

from __future__ import annotations

import http.cookiejar
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

MIN_PRICE = 5.0
MIN_DOLLAR_VOLUME = 20_000_000.0
LISTED_EXCHANGES = frozenset(
    {"NYSE", "NYSE American", "NasdaqGS", "NasdaqGM", "NasdaqCM"}
)
BLOCKED_NAME_PARTS = (
    "warrant",
    "preferred",
    "preference share",
    "notes due",
    " senior notes",
    "acquisition corp",
    "blank check",
)
SECTORS = (
    "Technology",
    "Healthcare",
    "Financial Services",
    "Consumer Cyclical",
    "Industrials",
    "Consumer Defensive",
    "Energy",
    "Basic Materials",
    "Real Estate",
    "Utilities",
    "Communication Services",
)
SCREENER_URL = "https://query1.finance.yahoo.com/v1/finance/screener"
PAGE_SIZE = 100
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def seats_path() -> Path:
    return Path(__file__).resolve().parents[2] / "data" / "universe" / "seats.json"


def blocked_name(name: str) -> bool:
    lowered = name.lower()
    return any(part in lowered for part in BLOCKED_NAME_PARTS)


def listing_from_quote(quote: dict) -> dict | None:
    """Turn one screener row into a listing, or drop it when the row is unusable."""
    symbol = str(quote.get("symbol") or "").strip()
    name = str(quote.get("longName") or quote.get("shortName") or "").strip()
    exchange = str(quote.get("fullExchangeName") or "").strip()
    price = quote.get("regularMarketPrice")
    shares = quote.get("averageDailyVolume3Month")
    market_cap = quote.get("marketCap")
    if not symbol or not name or exchange not in LISTED_EXCHANGES:
        return None
    if blocked_name(name):
        return None
    if not isinstance(price, (int, float)) or not isinstance(shares, (int, float)):
        return None
    if not isinstance(market_cap, (int, float)) or market_cap <= 0:
        return None
    if price <= MIN_PRICE or shares < 0:
        return None
    dollar_volume = float(price) * float(shares)
    if dollar_volume < MIN_DOLLAR_VOLUME:
        return None
    return {
        "symbol": symbol,
        "name": name,
        "exchange": exchange,
        "price": float(price),
        "market_cap": float(market_cap),
        "average_share_volume_3m": float(shares),
        "average_dollar_volume_3m": dollar_volume,
    }


def _seat(rows: list[dict], *, largest: bool) -> dict:
    """Pick one listing. Two classes of one company sit within 1% of market cap."""
    anchor = max(rows, key=lambda row: row["market_cap"]) if largest else min(rows, key=lambda row: row["market_cap"])
    if largest:
        band = [row for row in rows if row["market_cap"] >= anchor["market_cap"] * 0.99]
    else:
        band = [row for row in rows if row["market_cap"] <= anchor["market_cap"] * 1.01]
    return max(band, key=lambda row: (row["average_dollar_volume_3m"], row["market_cap"]))


def choose_pair(quotes: list[dict]) -> tuple[dict, dict, int]:
    """Return leader, underdog, and how many listings cleared the floor."""
    eligible = []
    seen: set[str] = set()
    for quote in quotes:
        listing = listing_from_quote(quote)
        if listing is None or listing["symbol"] in seen:
            continue
        seen.add(listing["symbol"])
        eligible.append(listing)
    if len(eligible) < 2:
        raise ValueError(f"only {len(eligible)} listings cleared the floor")
    return _seat(eligible, largest=True), _seat(eligible, largest=False), len(eligible)


def _opener() -> urllib.request.OpenerDirector:
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def _read(opener: urllib.request.OpenerDirector, url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with opener.open(request, timeout=30) as response:
        return response.read()


def _crumb(opener: urllib.request.OpenerDirector) -> str:
    try:
        _read(opener, "https://fc.yahoo.com")
    except urllib.error.HTTPError:
        pass
    return _read(opener, "https://query1.finance.yahoo.com/v1/test/getcrumb").decode().strip()


def _page(opener: urllib.request.OpenerDirector, crumb: str, sector: str, offset: int) -> dict:
    body = {
        "size": PAGE_SIZE,
        "offset": offset,
        "sortField": "intradaymarketcap",
        "sortType": "ASC",
        "quoteType": "EQUITY",
        "query": {
            "operator": "AND",
            "operands": [
                {"operator": "EQ", "operands": ["region", "us"]},
                {"operator": "EQ", "operands": ["sector", sector]},
                {"operator": "GT", "operands": ["intradayprice", MIN_PRICE]},
            ],
        },
    }
    url = SCREENER_URL + "?crumb=" + urllib.parse.quote(crumb)
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"},
    )
    with opener.open(request, timeout=45) as response:
        payload = json.loads(response.read().decode("utf-8"))
    result = payload["finance"]["result"][0]
    if not isinstance(result, dict):
        raise RuntimeError(f"{sector} screener returned no result")
    return result


def fetch_sector(opener: urllib.request.OpenerDirector, crumb: str, sector: str) -> tuple[list[dict], int]:
    quotes: list[dict] = []
    offset = 0
    total = 0
    while True:
        result = _page(opener, crumb, sector, offset)
        batch = result.get("quotes") or []
        total = int(result.get("total") or 0)
        if not isinstance(batch, list) or not batch:
            break
        quotes.extend(batch)
        offset += len(batch)
        if offset >= total:
            break
        time.sleep(0.35)
    return quotes, total


def build_seats(fetched_at: datetime | None = None) -> dict:
    opener = _opener()
    crumb = _crumb(opener)
    moment = fetched_at or datetime.now(timezone.utc).replace(microsecond=0)
    fields = []
    for index, sector in enumerate(SECTORS):
        if index:
            time.sleep(0.35)
        quotes, priced_above_floor = fetch_sector(opener, crumb, sector)
        leader, underdog, eligible_count = choose_pair(quotes)
        fields.append(
            {
                "sector": sector,
                "listings_priced_above_5": priced_above_floor,
                "eligible_count": eligible_count,
                "leader": leader,
                "underdog": underdog,
            }
        )
    return {
        "source": "Yahoo Finance screener",
        "source_url": SCREENER_URL,
        "as_of": moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "currency": "USD",
        "rules": {
            "region": "us",
            "quote_type": "EQUITY",
            "min_price": MIN_PRICE,
            "min_average_dollar_volume": MIN_DOLLAR_VOLUME,
            "volume_window": "3-month average share volume times latest price",
            "exchanges": sorted(LISTED_EXCHANGES),
            "leader": "largest market cap among listings that clear the floor",
            "underdog": "smallest market cap among listings that clear the floor",
            "share_classes": "when two listings are within 1% of market cap, keep the heavier dollar volume",
        },
        "fields": fields,
    }


def write_seats(document: dict, path: Path | None = None) -> Path:
    destination = path or seats_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return destination


def format_money(amount: float) -> str:
    if amount >= 1_000_000_000_000:
        return f"${amount / 1_000_000_000_000:.2f} trillion"
    if amount >= 1_000_000_000:
        return f"${amount / 1_000_000_000:.1f} billion"
    return f"${amount / 1_000_000:.0f} million"


def format_report(document: dict) -> str:
    lines = [
        f"US sector seats from {document['source']}",
        f"As of {document['as_of']}",
        "Floor: price above $5 and 3-month average daily dollar volume above $20 million.",
        "",
    ]
    for field in document["fields"]:
        leader = field["leader"]
        underdog = field["underdog"]
        lines.append(
            f"{field['sector']}: {leader['name']} ({leader['symbol']}, "
            f"{format_money(leader['market_cap'])}) / "
            f"{underdog['name']} ({underdog['symbol']}, {format_money(underdog['market_cap'])})"
            f"  [{field['eligible_count']} eligible of {field['listings_priced_above_5']} above $5]"
        )
    return "\n".join(lines) + "\n"
