"""Command-line interface for fetch, historical/current analysis, and demo runs."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from .analysis import analyze_to_directory
from .fetch import fetch_current_csv


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Aggregate NYC restaurant inspection records safely."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    fetch_parser = subparsers.add_parser(
        "fetch", help="Download the current official NYC Open Data CSV."
    )
    fetch_parser.add_argument("--output", type=Path, required=True)

    analyze_parser = subparsers.add_parser(
        "analyze", help="Analyze one or more official-format CSV parts."
    )
    analyze_parser.add_argument("--input", type=Path, action="append", required=True)
    analyze_parser.add_argument("--output", type=Path, required=True)
    analyze_parser.add_argument("--min-cuisine-events", type=int, default=250)

    demo_parser = subparsers.add_parser(
        "demo", help="Run the deterministic fictional fixture."
    )
    demo_parser.add_argument("--output", type=Path, required=True)
    demo_parser.add_argument("--min-cuisine-events", type=int, default=1)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "fetch":
        payload = fetch_current_csv(args.output)
    else:
        inputs = (
            args.input
            if args.command == "analyze"
            else [project_root() / "data" / "synthetic" / "inspection_rows.csv"]
        )
        result = analyze_to_directory(
            inputs,
            args.output,
            minimum_cuisine_events=args.min_cuisine_events,
        )
        payload = result.summary
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
