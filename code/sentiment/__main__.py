"""Score one JSON bundle and print the research labels."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sentiment.frames import labels_frame
from sentiment.io import dump_result, load_bundle
from sentiment.pipeline import run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Score a point-in-time news bundle into buy, sell, and hold research labels."
    )
    parser.add_argument("bundle", type=Path, help="JSON file with as_of, items, and optional seats")
    parser.add_argument(
        "--seats",
        type=Path,
        default=None,
        help="MarketPulse seats.json, used when the bundle does not include seats",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the JSON result instead of the pandas table",
    )
    args = parser.parse_args(argv)
    bundle = load_bundle(args.bundle, args.seats)
    result = run(
        list(bundle.items),
        list(bundle.seats),
        as_of=bundle.as_of,
        prior_labels=bundle.prior_labels,
        earnings=bundle.earnings,
        prices=list(bundle.prices),
        round_trip_bps=bundle.round_trip_bps,
    )
    if args.json:
        sys.stdout.write(dump_result(result))
        sys.stdout.write("\n")
        return 0
    frame = labels_frame(result)
    sys.stdout.write(
        f"session={result.session.action} monitor={result.session.monitor} accepted={result.accepted}\n"
    )
    sys.stdout.write(frame.to_string(index=False))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
