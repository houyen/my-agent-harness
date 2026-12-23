"""Billing invoice helpers backed by sqlite3."""

from __future__ import annotations

import sqlite3
from typing import Iterable


def get_invoice_total_cents(conn: sqlite3.Connection, invoice_id: int) -> int:
    row = conn.execute(
        "SELECT amount_cents FROM invoices WHERE id = ?",
        (invoice_id,),
    ).fetchone()
    return int(row[0]) if row else 0
