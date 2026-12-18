# SPEC: Ledger CLI CSV Export & Date Range Filter

Status: APPROVED

## Shared constraints
- Stdlib-only Python 3.10+ (no third-party packages).
- Preserve existing `--format json` output schema (`{"count": int, "total_cents": int, "entries": [...]}`) unchanged.
- Exit code `0` on success; exit code `2` with a clear `stderr` error message on invalid `--from` / `--to` date format or inverted range (`from > to`).
- CSV output must be UTF-8 with header `date,category,amount_cents,note` sorted by input order.

## Functional Requirements
- **FR-001:** Add `--format` CLI flag accepting `json` (default) or `csv`, writing CSV rows when `csv` is selected.
- **FR-002:** Add optional `--from YYYY-MM-DD` and `--to YYYY-MM-DD` flags to filter entries inclusively by `entry["date"]`.
- **FR-003:** Validate `--from` and `--to` using `datetime.date.fromisoformat` and verify `from_date <= to_date`; exit with status `2` on invalid input.

## Success Criteria
- **SC-001:** `python3 -m unittest input/test_ledger_cli.py` passes all existing JSON tests and new CSV + date filter tests.
- **SC-002:** Running `ledger_cli.py --format csv --from 2026-01-01 --to 2026-01-31` outputs valid RFC 4180 CSV with matching filtered rows and exit code `0`.

## Steps
1. Add date parsing/filtering helpers and `--from` / `--to` CLI validation.
2. Add CSV formatter and `--format csv|json` option.
3. Verify JSON backward compatibility and CSV/date edge cases via `unittest`.
