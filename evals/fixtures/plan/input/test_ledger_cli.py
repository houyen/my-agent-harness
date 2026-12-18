"""Unit tests for ledger_cli.py."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

import ledger_cli


class LedgerCliTests(unittest.TestCase):
    def test_summarize_json_schema(self) -> None:
        sample = [
            {"date": "2026-01-05", "category": "cloud", "amount_cents": 1500, "note": "db"},
            {"date": "2026-02-01", "category": "travel", "amount_cents": 2500, "note": "train"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            ndjson = Path(tmp) / "ledger.ndjson"
            ndjson.write_text("\n".join(json.dumps(x) for x in sample) + "\n", encoding="utf-8")
            loaded = ledger_cli.load_entries(ndjson)
            parsed = json.loads(ledger_cli.summarize_json(loaded))
        self.assertEqual(parsed["count"], 2)
        self.assertEqual(parsed["total_cents"], 4000)
        self.assertEqual(len(parsed["entries"]), 2)


if __name__ == "__main__":
    unittest.main()
