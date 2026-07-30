"""Command line entry point for tokest."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from tokest import (
    DEFAULT_SUFFIXES,
    HEURISTICS,
    build_report,
    format_table,
    write_sqlite,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="tokest",
        description="Estimate token counts per file with a pluggable heuristic.",
    )
    parser.add_argument("paths", nargs="*", type=Path, help="files or directories to scan")
    parser.add_argument(
        "--model",
        default="heuristic-v1",
        help="heuristic name (default: heuristic-v1)",
    )
    parser.add_argument(
        "--ext",
        action="append",
        default=None,
        help="restrict scanning to a suffix, repeatable",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    parser.add_argument(
        "--sqlite",
        type=Path,
        default=None,
        help="append rows to a sqlite database",
    )
    parser.add_argument(
        "--list-models",
        action="store_true",
        help="print known heuristic names and exit",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.list_models:
        for name in sorted(HEURISTICS):
            print(f"{name}\t{HEURISTICS[name].note}")
        return 0
    if not args.paths:
        print("tokest: at least one path is required", file=sys.stderr)
        return 2
    suffixes = tuple(args.ext) if args.ext else DEFAULT_SUFFIXES
    try:
        report = build_report(args.paths, args.model, suffixes)
    except KeyError as exc:
        print(str(exc).strip("'"), file=sys.stderr)
        return 2
    if args.sqlite is not None:
        write_sqlite(report, args.sqlite)
    if args.json:
        print(json.dumps(report.as_dict(), indent=2))
    else:
        print(format_table(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
