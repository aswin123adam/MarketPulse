"""Score aligned bars against the locked MP-001 rules."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

from marketpulse.model import Bar, iso_z, take_recent
from marketpulse.profiles import PROFILE_ORDER, Profile
from marketpulse.signals import action_of, momentum_by_epoch, one_bar_returns, sign_of
from marketpulse.spec import (
    CONFLICT_RATE_MAX,
    CUSTOM_DISAGREE_MAX,
    CUSTOM_DISAGREE_MIN,
    INTERVAL_SECONDS,
    INVALID_RATE_MAX,
    MATCH_RATE_MIN,
    MIN_CUSTOM_DATES,
    MIN_DECISIONS,
    MIN_RETURN_PAIRS,
    OFF_GRID_RATE_MAX,
    RETURN_CORR_MIN,
    SIGN_AGREEMENT_MIN,
    SIGN_P_MAX,
)
from marketpulse.stats import binomial_sf_ge, pearson, wilson_interval


def clock_match(bars_a: list[Bar], bars_b: list[Bar], step: int) -> dict:
    times_a = {bar.epoch for bar in bars_a}
    times_b = {bar.epoch for bar in bars_b}
    empty = {
        "window_start": None,
        "window_end": None,
        "n_expected_buckets": 0,
        "n_aligned": 0,
        "match_rate": None,
    }
    if not times_a or not times_b:
        return empty
    start = max(min(times_a), min(times_b))
    end = min(max(times_a), max(times_b))
    if start > end:
        return empty
    expected = range(start, end + 1, step)
    n_expected = len(expected)
    n_aligned = sum(1 for epoch in expected if epoch in times_a and epoch in times_b)
    return {
        "window_start": start,
        "window_end": end,
        "n_expected_buckets": n_expected,
        "n_aligned": n_aligned,
        "match_rate": (n_aligned / n_expected) if n_expected else None,
    }


def _fmt_rate(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.4f}"


def _fmt_p(value: float | None) -> str:
    if value is None:
        return "n/a"
    if value == 0.0:
        return "< 1e-300"
    if value < 1e-4:
        return f"{value:.2e}"
    return f"{value:.4f}"


def evaluate_profile(
    profile: Profile,
    binance_bars: list[Bar],
    coinbase_bars: list[Bar],
    binance_quality: dict,
    coinbase_quality: dict,
) -> tuple[dict, list[dict]]:
    step = INTERVAL_SECONDS[profile.interval]
    used_binance = take_recent(binance_bars, profile.history_bars())
    used_coinbase = take_recent(coinbase_bars, profile.history_bars())
    matched = clock_match(used_binance, used_coinbase, step)
    close_binance = {bar.epoch: bar.close for bar in used_binance}
    close_coinbase = {bar.epoch: bar.close for bar in used_coinbase}
    returns_binance = one_bar_returns(used_binance, step)
    returns_coinbase = one_bar_returns(used_coinbase, step)
    return_times = sorted(set(returns_binance) & set(returns_coinbase))
    correlation = pearson(
        [returns_binance[epoch] for epoch in return_times],
        [returns_coinbase[epoch] for epoch in return_times],
    )
    momentum_binance = momentum_by_epoch(used_binance, profile.lookback_bars, step)
    momentum_coinbase = momentum_by_epoch(used_coinbase, profile.lookback_bars, step)
    decision_times = sorted(set(momentum_binance) & set(momentum_coinbase))

    rows: list[dict] = []
    sign_hits = 0
    action_hits = 0
    outside_times: list[int] = []
    outside_hits = 0
    counts = {"binance": Counter(), "coinbase": Counter()}
    for epoch in decision_times:
        left = momentum_binance[epoch]
        right = momentum_coinbase[epoch]
        sign_left = sign_of(left)
        sign_right = sign_of(right)
        action_left = action_of(left, profile.threshold, profile.allow_short)
        action_right = action_of(right, profile.threshold, profile.allow_short)
        signs_agree = sign_left == sign_right
        actions_agree = action_left == action_right
        sign_hits += int(signs_agree)
        action_hits += int(actions_agree)
        counts["binance"][action_left] += 1
        counts["coinbase"][action_right] += 1
        if abs(left) > profile.threshold or abs(right) > profile.threshold:
            outside_times.append(epoch)
            outside_hits += int(signs_agree)
        open_time = datetime.fromtimestamp(epoch, timezone.utc)
        rows.append(
            {
                "profile": profile.name,
                "open_time": open_time,
                "close_binance": close_binance.get(epoch),
                "close_coinbase": close_coinbase.get(epoch),
                "momentum_binance": left,
                "momentum_coinbase": right,
                "sign_binance": sign_left,
                "sign_coinbase": sign_right,
                "signs_agree": signs_agree,
                "action_binance": action_left,
                "action_coinbase": action_right,
                "actions_agree": actions_agree,
            }
        )

    n_decisions = len(decision_times)
    sign_agreement = (sign_hits / n_decisions) if n_decisions else None
    action_agreement = (action_hits / n_decisions) if n_decisions else None
    sign_p = binomial_sf_ge(sign_hits, n_decisions) if n_decisions else None
    sign_ci = list(wilson_interval(sign_hits, n_decisions)) if n_decisions else None
    outside_n = len(outside_times)
    outside_agreement = (outside_hits / outside_n) if outside_n else None
    latest = None
    if rows:
        last = rows[-1]
        consensus = last["action_binance"] if last["actions_agree"] else "conflict"
        latest = {
            "open_time": iso_z(last["open_time"]),
            "momentum_binance": last["momentum_binance"],
            "momentum_coinbase": last["momentum_coinbase"],
            "action_binance": last["action_binance"],
            "action_coinbase": last["action_coinbase"],
            "consensus": consensus,
        }

    def window_iso(epoch: int | None) -> str | None:
        if epoch is None:
            return None
        return iso_z(datetime.fromtimestamp(epoch, timezone.utc))

    metrics = {
        "profile": profile.name,
        "description": profile.description,
        "interval": profile.interval,
        "lookback_bars": profile.lookback_bars,
        "threshold": profile.threshold,
        "allow_short": profile.allow_short,
        "eod_hour": profile.eod_hour,
        "n_bars_binance": len(used_binance),
        "n_bars_coinbase": len(used_coinbase),
        "binance_quality": binance_quality,
        "coinbase_quality": coinbase_quality,
        "window_start": window_iso(matched["window_start"]),
        "window_end": window_iso(matched["window_end"]),
        "n_expected_buckets": matched["n_expected_buckets"],
        "n_aligned": matched["n_aligned"],
        "match_rate": matched["match_rate"],
        "n_return_pairs": len(return_times),
        "return_correlation": correlation,
        "n_decisions": n_decisions,
        "sign_agreements": sign_hits,
        "sign_agreement": sign_agreement,
        "sign_agreement_ci95": sign_ci,
        "sign_p_value": sign_p,
        "n_outside_threshold": outside_n,
        "sign_agreement_outside_threshold": outside_agreement,
        "action_agreements": action_hits,
        "action_agreement": action_agreement,
        "action_counts": {
            "binance": {key: counts["binance"][key] for key in ("long", "short", "flat")},
            "coinbase": {key: counts["coinbase"][key] for key in ("long", "short", "flat")},
        },
        "latest": latest,
    }
    return metrics, rows


def _pair_disagreement(left: dict[str, str], right: dict[str, str]) -> dict:
    dates = sorted(set(left) & set(right))
    disagreements = sum(left[day] != right[day] for day in dates)
    n = len(dates)
    return {
        "n": n,
        "disagreements": disagreements,
        "disagreement_rate": (disagreements / n) if n else None,
    }


def _actions_by_date(rows: list[dict], source_key: str, eod_hour: int) -> dict[str, str]:
    found: dict[str, str] = {}
    for row in rows:
        moment = row["open_time"]
        if moment.hour != eod_hour:
            continue
        found[moment.date().isoformat()] = row[source_key]
    return found


def _consensus_by_date(rows: list[dict], eod_hour: int) -> dict[str, str]:
    left = _actions_by_date(rows, "action_binance", eod_hour)
    right = _actions_by_date(rows, "action_coinbase", eod_hour)
    return {day: left[day] for day in left.keys() & right.keys() if left[day] == right[day]}


def build_customization(rows_by_profile: dict[str, list[dict]], profiles: dict[str, Profile]) -> dict:
    consensus = {
        name: _consensus_by_date(rows_by_profile[name], profiles[name].eod_hour) for name in PROFILE_ORDER
    }
    pairs = {
        "day_trade_vs_long_hold": _pair_disagreement(consensus["day_trade"], consensus["long_hold"]),
        "day_trade_vs_cfd": _pair_disagreement(consensus["day_trade"], consensus["cfd"]),
        "cfd_vs_long_hold": _pair_disagreement(consensus["cfd"], consensus["long_hold"]),
    }
    per_source = {}
    for source_key, label in (("action_binance", "binance"), ("action_coinbase", "coinbase")):
        maps = {
            name: _actions_by_date(rows_by_profile[name], source_key, profiles[name].eod_hour)
            for name in PROFILE_ORDER
        }
        per_source[label] = {
            "day_trade_vs_long_hold": _pair_disagreement(maps["day_trade"], maps["long_hold"]),
        }
    primary = pairs["day_trade_vs_long_hold"]
    return {
        "n": primary["n"],
        "disagreements": primary["disagreements"],
        "disagreement_rate": primary["disagreement_rate"],
        "primary_pair": "day_trade_vs_long_hold",
        "rule": "Consensus action at the last closed bar of each UTC date.",
        "pairs": pairs,
        "per_source": per_source,
    }


def judge(profiles: dict[str, dict], custom: dict) -> dict:
    checks: list[dict] = []

    def add(claim: str, name: str, status: str, detail: str) -> None:
        checks.append({"claim": claim, "name": name, "status": status, "detail": detail})

    for name in PROFILE_ORDER:
        metrics = profiles[name]
        bars_ok = metrics["n_bars_binance"] > 0 and metrics["n_bars_coinbase"] > 0
        add(
            "unification",
            f"{name} closed bars",
            "pass" if bars_ok else "block",
            f"binance {metrics['n_bars_binance']}, coinbase {metrics['n_bars_coinbase']}",
        )
        for source in ("binance", "coinbase"):
            quality = metrics[f"{source}_quality"]
            invalid = quality.get("invalid_rate")
            off_grid = quality.get("off_grid_rate")
            conflicts = quality.get("conflict_rate")
            add(
                "unification",
                f"{name} {source} invalid rate",
                "block" if invalid is None else ("pass" if invalid <= INVALID_RATE_MAX else "block"),
                f"invalid rate {_fmt_rate(invalid)} vs max {INVALID_RATE_MAX:.2f}",
            )
            add(
                "signal_stability",
                f"{name} {source} invalid rate",
                "block" if invalid is None else ("pass" if invalid <= INVALID_RATE_MAX else "block"),
                f"invalid rate {_fmt_rate(invalid)} vs max {INVALID_RATE_MAX:.2f}",
            )
            grid_status = "block" if off_grid is None else ("pass" if off_grid <= OFF_GRID_RATE_MAX else "block")
            conflict_status = (
                "block" if conflicts is None else ("pass" if conflicts <= CONFLICT_RATE_MAX else "block")
            )
            add(
                "unification",
                f"{name} {source} off-grid rate",
                grid_status,
                f"off-grid rate {_fmt_rate(off_grid)} vs max {OFF_GRID_RATE_MAX:.2f}",
            )
            add(
                "signal_stability",
                f"{name} {source} off-grid rate",
                grid_status,
                f"off-grid rate {_fmt_rate(off_grid)} vs max {OFF_GRID_RATE_MAX:.2f}",
            )
            add(
                "unification",
                f"{name} {source} conflict rate",
                conflict_status,
                f"conflict rate {_fmt_rate(conflicts)} vs max {CONFLICT_RATE_MAX:.2f}",
            )
            add(
                "signal_stability",
                f"{name} {source} conflict rate",
                conflict_status,
                f"conflict rate {_fmt_rate(conflicts)} vs max {CONFLICT_RATE_MAX:.2f}",
            )
        overlap_ok = metrics["n_expected_buckets"] >= MIN_DECISIONS
        add(
            "unification",
            f"{name} overlap length",
            "pass" if overlap_ok else "block",
            f"{metrics['n_expected_buckets']} buckets vs minimum {MIN_DECISIONS}",
        )
        add(
            "signal_stability",
            f"{name} overlap length",
            "pass" if overlap_ok else "block",
            f"{metrics['n_expected_buckets']} buckets vs minimum {MIN_DECISIONS}",
        )
        match_rate = metrics["match_rate"]
        if not overlap_ok or match_rate is None:
            match_status = "block"
        elif match_rate < MATCH_RATE_MIN:
            match_status = "fail"
        else:
            match_status = "pass"
        add(
            "unification",
            f"{name} clock match",
            match_status,
            f"match rate {_fmt_rate(match_rate)} vs minimum {MATCH_RATE_MIN:.2f}",
        )
        add(
            "signal_stability",
            f"{name} clock match",
            "block" if match_status != "pass" else "pass",
            f"signal test waits on a matched clock ({_fmt_rate(match_rate)})",
        )
        pairs = metrics["n_return_pairs"]
        correlation = metrics["return_correlation"]
        if pairs < MIN_RETURN_PAIRS or correlation is None:
            corr_status = "block"
        elif correlation < RETURN_CORR_MIN:
            corr_status = "fail"
        else:
            corr_status = "pass"
        add(
            "unification",
            f"{name} return correlation",
            corr_status,
            f"r {_fmt_rate(correlation)} on {pairs} pairs vs minimum {RETURN_CORR_MIN:.2f}",
        )
        decisions = metrics["n_decisions"]
        agreement = metrics["sign_agreement"]
        p_value = metrics["sign_p_value"]
        sample_ok = decisions >= MIN_DECISIONS
        add(
            "signal_stability",
            f"{name} decision count",
            "pass" if sample_ok else "block",
            f"{decisions} paired momentum readings vs minimum {MIN_DECISIONS}",
        )
        if agreement is None:
            agree_status = "block"
        elif agreement >= SIGN_AGREEMENT_MIN:
            agree_status = "pass"
        else:
            agree_status = "fail"
        if p_value is None:
            p_status = "block"
        elif p_value < SIGN_P_MAX:
            p_status = "pass"
        else:
            p_status = "fail"
        add(
            "signal_stability",
            f"{name} sign agreement",
            agree_status,
            f"agreement {_fmt_rate(agreement)} vs minimum {SIGN_AGREEMENT_MIN:.2f}",
        )
        add(
            "signal_stability",
            f"{name} sign p-value",
            p_status,
            f"one-sided p {_fmt_p(p_value)} vs Bonferroni cutoff {SIGN_P_MAX:.6f}",
        )

    custom_n = custom["n"]
    custom_rate = custom["disagreement_rate"]
    add(
        "customization",
        "day-trade vs long-hold sample",
        "pass" if custom_n >= MIN_CUSTOM_DATES else "block",
        f"{custom_n} consensus dates vs minimum {MIN_CUSTOM_DATES}",
    )
    if custom_n < MIN_CUSTOM_DATES or custom_rate is None:
        band_status = "block"
    elif CUSTOM_DISAGREE_MIN <= custom_rate <= CUSTOM_DISAGREE_MAX:
        band_status = "pass"
    else:
        band_status = "fail"
    add(
        "customization",
        "day-trade vs long-hold disagreement",
        band_status,
        (
            f"disagreement {_fmt_rate(custom_rate)} vs band "
            f"{CUSTOM_DISAGREE_MIN:.2f} to {CUSTOM_DISAGREE_MAX:.2f}"
        ),
    )

    def rollup(claim: str) -> str:
        subset = [check for check in checks if check["claim"] == claim]
        if not subset or any(check["status"] == "block" for check in subset):
            return "inconclusive"
        if any(check["status"] == "fail" for check in subset):
            return "weaken"
        return "support"

    reasons = [check["detail"] for check in checks if check["status"] != "pass"]
    if not reasons:
        reasons.append("All pre-registered checks passed.")
    return {
        "unification": rollup("unification"),
        "signal_stability": rollup("signal_stability"),
        "customization": rollup("customization"),
        "reasons": reasons,
        "checks": checks,
    }
