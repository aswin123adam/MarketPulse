"""Public candle downloads. Live mode only."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from marketpulse.profiles import PROFILE_ORDER, PROFILES
from marketpulse.spec import (
    BINANCE_PAGE_BARS,
    BINANCE_SYMBOL,
    BINANCE_URL,
    COINBASE_PAGE_BARS,
    COINBASE_URL,
    FETCH_BUFFER_BARS,
    HTTP_ATTEMPTS,
    HTTP_TIMEOUT_SECONDS,
    INTERVAL_SECONDS,
    MAX_PAGES,
    REQUEST_PAUSE_SECONDS,
    USER_AGENT,
)


class HttpError(RuntimeError):
    """A public feed failed after the allowed retries."""


def needed_by_interval() -> dict[str, int]:
    needed: dict[str, int] = {}
    for name in PROFILE_ORDER:
        profile = PROFILES[name]
        needed[profile.interval] = max(needed.get(profile.interval, 0), profile.history_bars())
    return needed


def get_json(url: str) -> tuple[object, dict]:
    retry_status = {429, 500, 502, 503, 504}
    last_error: Exception | None = None
    for attempt in range(1, HTTP_ATTEMPTS + 1):
        if attempt > 1:
            time.sleep(REQUEST_PAUSE_SECONDS * attempt)
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        )
        try:
            with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:
                raw = response.read()
                status = response.status
            payload = json.loads(raw.decode("utf-8"))
            return payload, {"url": url, "status": status, "attempts": attempt}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
            last_error = HttpError(f"HTTP {exc.code} for {url}: {detail}")
            if exc.code not in retry_status or attempt == HTTP_ATTEMPTS:
                raise last_error from exc
        except urllib.error.URLError as exc:
            last_error = HttpError(f"network error for {url}: {exc.reason}")
            if attempt == HTTP_ATTEMPTS:
                raise last_error from exc
        except json.JSONDecodeError as exc:
            raise HttpError(f"response was not JSON for {url}") from exc
    raise HttpError(f"failed to fetch {url}") from last_error


def _closed_epochs(epochs: list[int], step: int, as_of_epoch: int) -> int:
    return len({epoch for epoch in epochs if epoch + step <= as_of_epoch})


def _page_epochs(payload: list, divisor: int) -> list[int]:
    epochs = []
    for row in payload:
        if isinstance(row, list) and row:
            try:
                epochs.append(int(row[0]) // divisor)
            except (TypeError, ValueError):
                continue
    return epochs


def _fetch_binance(interval: str, bars_needed: int, as_of: datetime) -> tuple[list, list[dict]]:
    step = INTERVAL_SECONDS[interval]
    target = bars_needed + FETCH_BUFFER_BARS
    as_of_epoch = int(as_of.timestamp())
    end_ms = as_of_epoch * 1000
    pages: list = []
    log: list[dict] = []
    seen_oldest: int | None = None
    for page_index in range(MAX_PAGES):
        if page_index:
            time.sleep(REQUEST_PAUSE_SECONDS)
        query = urllib.parse.urlencode(
            {
                "symbol": BINANCE_SYMBOL,
                "interval": interval,
                "limit": BINANCE_PAGE_BARS,
                "endTime": end_ms,
            }
        )
        payload, meta = get_json(f"{BINANCE_URL}?{query}")
        if not isinstance(payload, list):
            raise HttpError(f"Binance returned an unexpected body for {meta['url']}")
        pages.append(payload)
        log.append({**meta, "source": "binance", "interval": interval, "n_rows": len(payload)})
        epochs = _page_epochs(payload, 1000)
        if not epochs:
            break
        oldest = min(epochs)
        if seen_oldest is not None and oldest >= seen_oldest:
            break
        seen_oldest = oldest
        end_ms = oldest * 1000 - 1
        collected = []
        for page in pages:
            collected.extend(_page_epochs(page, 1000))
        if _closed_epochs(collected, step, as_of_epoch) >= target:
            break
    return pages, log


def _fetch_coinbase(interval: str, bars_needed: int, as_of: datetime) -> tuple[list, list[dict]]:
    step = INTERVAL_SECONDS[interval]
    target = bars_needed + FETCH_BUFFER_BARS
    as_of_epoch = int(as_of.timestamp())
    end = as_of.astimezone(timezone.utc)
    pages: list = []
    log: list[dict] = []
    seen_oldest: int | None = None
    for page_index in range(MAX_PAGES):
        if page_index:
            time.sleep(REQUEST_PAUSE_SECONDS)
        start = end - timedelta(seconds=COINBASE_PAGE_BARS * step)
        query = urllib.parse.urlencode(
            {
                "granularity": step,
                "start": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "end": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
        payload, meta = get_json(f"{COINBASE_URL}?{query}")
        if not isinstance(payload, list):
            raise HttpError(f"Coinbase returned an unexpected body for {meta['url']}")
        pages.append(payload)
        log.append({**meta, "source": "coinbase", "interval": interval, "n_rows": len(payload)})
        epochs = _page_epochs(payload, 1)
        if not epochs:
            break
        oldest = min(epochs)
        if seen_oldest is not None and oldest >= seen_oldest:
            break
        seen_oldest = oldest
        end = datetime.fromtimestamp(oldest + step, timezone.utc)
        collected = []
        for page in pages:
            collected.extend(_page_epochs(page, 1))
        if _closed_epochs(collected, step, as_of_epoch) >= target:
            break
    return pages, log


def fetch_series(source: str, interval: str, bars_needed: int, as_of: datetime) -> tuple[list, list[dict]]:
    if source == "binance":
        return _fetch_binance(interval, bars_needed, as_of)
    if source == "coinbase":
        return _fetch_coinbase(interval, bars_needed, as_of)
    raise ValueError(f"unknown source {source}")


def fetch_all(as_of: datetime) -> tuple[dict[tuple[str, str], list], list[dict]]:
    payloads: dict[tuple[str, str], list] = {}
    requests: list[dict] = []
    first = True
    for interval, bars_needed in needed_by_interval().items():
        for source in ("binance", "coinbase"):
            if not first:
                time.sleep(REQUEST_PAUSE_SECONDS)
            first = False
            pages, log = fetch_series(source, interval, bars_needed, as_of)
            payloads[(source, interval)] = pages
            requests.extend(log)
    return payloads, requests
