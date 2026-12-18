#!/usr/bin/env python3
"""Minimal ledger summary CLI."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any


def load_entries(path: Path) -> list[dict[str, Any]]:
    """Read newline-delimited JSON ledger entries."""
    entries: list[dict[str, Any]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        entries.append(json.loads(line))
    return entries


def summarize_json(entries: list[dict[str, Any]]) -> str:
    """Render ledger entries in the default JSON summary schema."""
    payload = {
        "count": len(entries),
        "total_cents": sum(int(item["amount_cents"]) for item in entries),
        "entries": entries,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Summarize NDJSON ledger entries.")
    parser.add_argument("input_file", type=Path, help="Path to NDJSON ledger file")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    entries = load_entries(args.input_file)
    print(summarize_json(entries))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
