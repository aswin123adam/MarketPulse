"""Run MP-001 live, or repeat it from a frozen fixture."""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from marketpulse.analysis import build_customization, evaluate_profile, judge
from marketpulse.model import iso_z, parse_binance_pages, parse_coinbase_pages, quality_from_stats
from marketpulse.profiles import PROFILE_ORDER, PROFILES, method_snapshot
from marketpulse.sources import HttpError, fetch_all, fetch_series
from marketpulse.spec import (
    BINANCE_SYMBOL,
    COINBASE_PRODUCT,
    EXPERIMENT_ID,
    FETCH_BUFFER_BARS,
    HYPOTHESIS,
    INSTRUMENT,
    criteria_snapshot,
)

DISCLAIMER = (
    "Placeholder momentum reading for experiment MP-001. "
    "Not a forecast and not investment advice."
)
METHOD_FIELDS = (
    "interval",
    "lookback_bars",
    "threshold",
    "allow_short",
    "eod_hour",
    "history_bars",
)


class ProtocolError(RuntimeError):
    """The fixture does not match the locked method."""


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def experiment_dir() -> Path:
    return repo_root() / "experiments" / "001-cross-source-signal"


def default_fixture() -> Path:
    return experiment_dir() / "fixtures" / "latest"


def _dump(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _method_core(snapshot: dict) -> dict:
    core = {}
    for name in PROFILE_ORDER:
        if name not in snapshot:
            raise ProtocolError(f"fixture is missing the {name} profile")
        core[name] = {field: snapshot[name][field] for field in METHOD_FIELDS}
    return core


def write_fixture(
    directory: Path,
    as_of: datetime,
    payloads: dict[tuple[str, str], list],
    requests: list[dict],
) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    files = {}
    for source, interval in sorted(payloads):
        name = f"{source}_{interval}.json"
        path = directory / name
        _dump(path, {"source": source, "interval": interval, "pages": payloads[(source, interval)]})
        files[f"{source}_{interval}"] = {"name": name, "sha256": _sha256(path)}
    manifest = {
        "as_of": iso_z(as_of),
        "criteria": criteria_snapshot(),
        "experiment_id": EXPERIMENT_ID,
        "files": files,
        "hypothesis": HYPOTHESIS,
        "instrument": INSTRUMENT,
        "profiles": method_snapshot(),
        "requests": requests,
        "runtime": {"platform": platform.platform(), "python": sys.version},
    }
    _dump(directory / "manifest.json", manifest)


def load_fixture(directory: Path) -> tuple[datetime, dict[tuple[str, str], list], dict]:
    manifest_path = directory / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"no fixture manifest at {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for key in ("as_of", "criteria", "files", "profiles"):
        if key not in manifest:
            raise ProtocolError(f"fixture manifest is missing {key}")
    if manifest["criteria"] != criteria_snapshot():
        raise ProtocolError(
            "Fixture pass rules do not match the current protocol. Refusing to re-score."
        )
    if _method_core(manifest["profiles"]) != _method_core(method_snapshot()):
        raise ProtocolError(
            "Fixture profile settings do not match the current protocol. Refusing to re-score."
        )
    payloads: dict[tuple[str, str], list] = {}
    for info in manifest["files"].values():
        path = directory / info["name"]
        digest = _sha256(path)
        if digest != info["sha256"]:
            raise ProtocolError(f"fixture file {info['name']} does not match its saved hash")
        body = json.loads(path.read_text(encoding="utf-8"))
        payloads[(body["source"], body["interval"])] = body["pages"]
    as_of = datetime.strptime(manifest["as_of"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return as_of, payloads, manifest


def _parse_series(source: str, interval: str, pages: list, as_of: datetime):
    if source == "binance":
        bars, stats = parse_binance_pages(pages, interval, as_of)
    elif source == "coinbase":
        bars, stats = parse_coinbase_pages(pages, interval, as_of)
    else:
        raise ProtocolError(f"fixture has an unknown source {source}")
    return bars, quality_from_stats(stats, len(bars))


def score_payloads(as_of: datetime, payloads: dict[tuple[str, str], list], mode: str) -> tuple[dict, list[dict]]:
    parsed = {}
    for (source, interval), pages in payloads.items():
        parsed[(source, interval)] = _parse_series(source, interval, pages, as_of)
    metrics: dict[str, dict] = {}
    rows_by_profile: dict[str, list[dict]] = {}
    for name in PROFILE_ORDER:
        profile = PROFILES[name]
        try:
            binance_bars, binance_quality = parsed[("binance", profile.interval)]
            coinbase_bars, coinbase_quality = parsed[("coinbase", profile.interval)]
        except KeyError as exc:
            raise ProtocolError(f"fixture is missing candles for {exc.args[0]}") from exc
        metrics[name], rows_by_profile[name] = evaluate_profile(
            profile,
            binance_bars,
            coinbase_bars,
            binance_quality,
            coinbase_quality,
        )
    custom = build_customization(rows_by_profile, PROFILES)
    verdicts = judge(metrics, custom)
    result = {
        "as_of": iso_z(as_of),
        "criteria": criteria_snapshot(),
        "customization": custom,
        "disclaimer": DISCLAIMER,
        "experiment_id": EXPERIMENT_ID,
        "hypothesis": HYPOTHESIS,
        "instrument": INSTRUMENT,
        "mode": mode,
        "profiles": metrics,
        "sources": {"binance": BINANCE_SYMBOL, "coinbase": COINBASE_PRODUCT},
        "verdicts": verdicts,
    }
    flat_rows: list[dict] = []
    for name in PROFILE_ORDER:
        flat_rows.extend(rows_by_profile[name])
    return result, flat_rows


def _pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value * 100:.1f}%"


def _p(value: float | None) -> str:
    if value is None:
        return "n/a"
    if value == 0.0:
        return "< 1e-300"
    if value < 1e-4:
        return f"{value:.2e}"
    return f"{value:.4f}"


def render_summary(result: dict) -> str:
    lines = [
        f"MarketPulse {result['experiment_id']}",
        f"Instrument: {result['instrument']}",
        f"As of: {result['as_of']}",
        f"Mode: {result['mode']}",
        f"Feeds: Binance {BINANCE_SYMBOL}, Coinbase {COINBASE_PRODUCT}",
        "",
        "Hypothesis",
        result["hypothesis"],
        "",
    ]
    for name in PROFILE_ORDER:
        metrics = result["profiles"][name]
        short = "short allowed" if metrics["allow_short"] else "long or flat only"
        lines.append(
            f"{name} ({metrics['interval']}, lookback {metrics['lookback_bars']}, "
            f"threshold {_pct(metrics['threshold'])}, {short})"
        )
        lines.append(
            f"  bars used: binance {metrics['n_bars_binance']}, coinbase {metrics['n_bars_coinbase']}"
        )
        lines.append(
            f"  clock match: {_pct(metrics['match_rate'])} of {metrics['n_expected_buckets']} buckets"
        )
        lines.append(
            f"  one-bar return correlation: {_p(metrics['return_correlation'])} "
            f"on {metrics['n_return_pairs']} pairs"
        )
        ci = metrics["sign_agreement_ci95"]
        ci_text = "n/a" if not ci else f"{_pct(ci[0])} to {_pct(ci[1])}"
        lines.append(
            f"  sign agreement: {_pct(metrics['sign_agreement'])} "
            f"(95% CI {ci_text}), one-sided p-value {_p(metrics['sign_p_value'])}"
        )
        lines.append(f"  action agreement (descriptive): {_pct(metrics['action_agreement'])}")
        latest = metrics["latest"]
        if latest is None:
            lines.append("  latest consensus: none")
        else:
            lines.append(
                f"  latest consensus: {latest['consensus']} at {latest['open_time']} "
                f"(binance {latest['action_binance']} {_pct(latest['momentum_binance'])}, "
                f"coinbase {latest['action_coinbase']} {_pct(latest['momentum_coinbase'])})"
            )
        lines.append("")
    custom = result["customization"]
    lines.append("Customization")
    lines.append(
        "  day-trade vs long-hold consensus disagreement: "
        f"{custom['disagreements']}/{custom['n']} dates ({_pct(custom['disagreement_rate'])})"
    )
    lines.append("  pre-registered band: 15% to 85%")
    for label, pair in result["customization"]["pairs"].items():
        if label == "day_trade_vs_long_hold":
            continue
        lines.append(
            f"  descriptive {label}: {pair['disagreements']}/{pair['n']} "
            f"({_pct(pair['disagreement_rate'])})"
        )
    lines.append("")
    verdicts = result["verdicts"]
    lines.append("Verdicts")
    lines.append(f"  unification: {verdicts['unification']}")
    lines.append(f"  signal stability: {verdicts['signal_stability']}")
    lines.append(f"  customization: {verdicts['customization']}")
    lines.append("")
    lines.append("Why")
    for reason in verdicts["reasons"]:
        lines.append(f"  - {reason}")
    lines.append("")
    lines.append(result["disclaimer"])
    return "\n".join(lines) + "\n"


def write_decisions(path: Path, rows: list[dict]) -> None:
    fields = [
        "profile",
        "open_time",
        "close_binance",
        "close_coinbase",
        "momentum_binance",
        "momentum_coinbase",
        "sign_binance",
        "sign_coinbase",
        "signs_agree",
        "action_binance",
        "action_coinbase",
        "actions_agree",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "profile": row["profile"],
                    "open_time": iso_z(row["open_time"]),
                    "close_binance": format(row["close_binance"], ".12g"),
                    "close_coinbase": format(row["close_coinbase"], ".12g"),
                    "momentum_binance": format(row["momentum_binance"], ".12g"),
                    "momentum_coinbase": format(row["momentum_coinbase"], ".12g"),
                    "sign_binance": row["sign_binance"],
                    "sign_coinbase": row["sign_coinbase"],
                    "signs_agree": "true" if row["signs_agree"] else "false",
                    "action_binance": row["action_binance"],
                    "action_coinbase": row["action_coinbase"],
                    "actions_agree": "true" if row["actions_agree"] else "false",
                }
            )


def publish(directory: Path, result: dict, rows: list[dict]) -> None:
    summary = render_summary(result)
    directory.mkdir(parents=True, exist_ok=True)
    _dump(directory / "results.json", result)
    (directory / "summary.txt").write_text(summary, encoding="utf-8")
    write_decisions(directory / "decisions.csv", rows)
    if directory.resolve() == default_fixture().resolve():
        root = experiment_dir()
        root.mkdir(parents=True, exist_ok=True)
        _dump(root / "results.json", result)
        (root / "summary.txt").write_text(summary, encoding="utf-8")
        write_decisions(root / "decisions.csv", rows)
    print(summary, end="")


def run_live(fixture_dir: Path | None = None) -> dict:
    directory = fixture_dir or default_fixture()
    as_of = datetime.now(timezone.utc).replace(microsecond=0)
    payloads, requests = fetch_all(as_of)
    write_fixture(directory, as_of, payloads, requests)
    result, rows = score_payloads(as_of, payloads, "live")
    publish(directory, result, rows)
    return result


def run_replay(fixture_dir: Path | None = None) -> dict:
    directory = fixture_dir or default_fixture()
    as_of, payloads, _manifest = load_fixture(directory)
    result, rows = score_payloads(as_of, payloads, "replay")
    publish(directory, result, rows)
    return result


def run_latest(as_json: bool = False) -> dict:
    """One refresh of the same signal contract. This does not re-score the experiment."""
    as_of = datetime.now(timezone.utc).replace(microsecond=0)
    profiles_out = []
    first = True
    for name in PROFILE_ORDER:
        profile = PROFILES[name]
        needed = profile.lookback_bars + FETCH_BUFFER_BARS + 2
        parsed = {}
        for source in ("binance", "coinbase"):
            if not first:
                time.sleep(0.25)
            first = False
            pages, _log = fetch_series(source, profile.interval, needed, as_of)
            parsed[source] = _parse_series(source, profile.interval, pages, as_of)
        metrics, _rows = evaluate_profile(
            profile,
            parsed["binance"][0],
            parsed["coinbase"][0],
            parsed["binance"][1],
            parsed["coinbase"][1],
        )
        latest = metrics["latest"]
        profiles_out.append(
            {
                "profile": name,
                "description": profile.description,
                "interval": profile.interval,
                "lookback_bars": profile.lookback_bars,
                "threshold": profile.threshold,
                "allow_short": profile.allow_short,
                "latest": latest,
            }
        )
    document = {
        "app": "MarketPulse",
        "as_of": iso_z(as_of),
        "disclaimer": DISCLAIMER,
        "experiment_id": EXPERIMENT_ID,
        "instrument": INSTRUMENT,
        "profiles": profiles_out,
    }
    if as_json:
        print(json.dumps(document, indent=2, sort_keys=True))
    else:
        print(f"MarketPulse latest  {document['as_of']}  {INSTRUMENT}")
        for item in profiles_out:
            latest = item["latest"]
            if latest is None:
                print(f"  {item['profile']}: no closed signal")
                continue
            print(
                f"  {item['profile']}: consensus {latest['consensus']} at {latest['open_time']} "
                f"(binance {latest['action_binance']}, coinbase {latest['action_coinbase']})"
            )
        print(DISCLAIMER)
    return document
