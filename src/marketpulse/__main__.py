"""Command line for the MarketPulse placeholder."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from marketpulse.experiment import ProtocolError, run_latest, run_live, run_replay
from marketpulse.sources import HttpError
from marketpulse.universe import build_seats, format_report, write_seats


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="marketpulse",
        description="MarketPulse placeholder. Experiment MP-001 compares two free Bitcoin feeds.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    experiment = sub.add_parser("experiment", help="Run or replay experiment MP-001")
    experiment_sub = experiment.add_subparsers(dest="mode", required=True)
    live = experiment_sub.add_parser("live", help="Download public candles and score them")
    live.add_argument("--fixture-dir", type=Path)
    replay = experiment_sub.add_parser("replay", help="Score a saved fixture with no network")
    replay.add_argument("--fixture-dir", type=Path)

    latest = sub.add_parser("latest", help="Print the current placeholder signal for each profile")
    latest.add_argument("--json", action="store_true", help="Print the signal contract as JSON")
    sub.add_parser("universe", help="Rank current US listings into a leader and an underdog per sector")

    args = parser.parse_args(argv)
    try:
        if args.command == "universe":
            document = build_seats()
            destination = write_seats(document)
            print(format_report(document), end="")
            print(f"Wrote {destination}")
            return 0
        if args.command == "latest":
            run_latest(as_json=args.json)
            return 0
        if args.mode == "live":
            run_live(args.fixture_dir)
            return 0
        run_replay(args.fixture_dir)
        return 0
    except (HttpError, ProtocolError, FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def main() -> None:
    sys.exit(run())


if __name__ == "__main__":
    main()
