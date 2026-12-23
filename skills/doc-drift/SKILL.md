---
name: doc-drift
description: >-
  Compare checked-in design docs, plans, or READMEs against the current codebase
  and report ONLY verified divergences with both design and code evidence.
  Read-only; never edits code or docs. Trigger on "doc drift", "check doc drift",
  "spec drift", "kiểm tra lệch tài liệu", "docs còn khớp code không", or "/doc-drift".
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "1.0.0-personal"
  origin: "Original to my-agent-harness (MIT, 2026-12-23); adapts drift-classification ideas from google/elephant-goldfish-model egm-drift-report (Apache-2.0, commit b60338cd), rewritten from scratch"
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Skill: doc-drift

## WHAT

- **Purpose:** detect where checked-in specifications, plans, or READMEs have diverged from the actual source code, and return a prioritized, evidence-backed report so a human can decide whether to update the code, correct the doc, or record an accepted deviation.
- **Trigger:** after a feature lands, before onboarding/handover, or when the user asks whether docs still match the codebase (`"doc drift"`, `"spec drift"`, `"kiểm tra lệch tài liệu"`, `"docs còn khớp code không"`, `"/doc-drift"`).
- **Non-goals:** strictly read-only—never edit source code or documentation; do not perform general code quality review (use `/qc-code`); do not require external CLIs or format tools.
- **Default target scope:** if the user passes specific file(s) or directory, audit those. Otherwise audit `docs/PLAN-*.md` and `README.md` (plus `README.*.md` if present), excluding `docs/archive/`, `out/`, and `.scratch/`.

## HOW

1. **Resolve targets:** list the target documents in the active scope. If no matching documents exist, ask one direct question for the path to audit and stop.
2. **Audit sequentially (one document at a time):** avoid loading the whole repository at once. For each document:
   - **Extract concrete claims:** read the document and identify stated behaviors, file paths, CLI flags, function/class/field names, config keys, counts, and constraints.
   - **Verify against live code:** read the referenced files or search the codebase with read/grep tools. Never rely on memory or summaries.
   - **Detect divergences:** look for missing features/flags, incomplete models/schemas, hardcoded shortcuts replacing planned logic, wrong paths/counts/defaults, or architectural divergence.
   - **Filter strictly:** report **differences only**; do not list what already matches. If nothing diverges, record `No drift detected.`
3. **Require two-sided evidence:** every reported divergence MUST cite both:
   - `Design:` `<doc-path>:<line>` and the stated requirement/claim.
   - `Code:` `<file-path>:<line>` showing actual behavior, OR the exact search pattern/path that returned zero matches.
   If either side cannot be verified, do not report it as a confirmed drift.
4. **Classify each divergence** into exactly one category:
   - `Missing implementation` — the document specifies it and the codebase has no trace of it.
   - `Intentional deviation` — the code differs deliberately; **must** include `Record:` citing the commit, issue, code comment, or newer plan/ADR that explains why.
   - `Unexplained deviation` — the code differs and no record explains the choice.
5. **Prioritize and recommend one action:**
   - **Priority (`High` | `Medium` | `Low`):** add a one-sentence reason. Rate `High` when someone trusting the document would build broken code or run a failing command; rate `Low` for minor wording/naming drift.
   - **Proposed action:** choose exactly one of `Code change` | `Design correction` | `Accept deviation`. An `Intentional deviation` **never** gets `Code change`.
6. **Deliver the report (artifact-first for large audits):**
   - Sort findings `High` → `Medium` → `Low` under each `## <repo-relative-doc-path>` heading using this layout:
     ```markdown
     ## <repo-relative-doc-path>

     - **[<Priority>] <Classification>:** <concise divergence>
       - Design: `<doc-path>:<line>` — <claim>
       - Code: `<file-path>:<line>` — <actual state or search with 0 hits>
       - Record: <commit/issue/comment/newer doc; include only for Intentional deviation>
       - Priority: <one-sentence reason>
       - Proposed action: `Code change` | `Design correction` | `Accept deviation`
     ```
   - If the audit covers multiple documents or yields more than 10 findings, write the full report to `.scratch/YYYY-MM-DD-doc-drift.md` (or a user-requested path) and return only a compact summary table plus the file path in chat. For small audits, output directly in chat.

## Failure boundaries
- Never modify source code or checked-in documentation during `/doc-drift`; wait for human approval before applying any proposed action.
- If a document references external systems or runtime state that cannot be checked locally, note it as `Unchecked` separately rather than calling it drift.
- If a document is purely conceptual with no checkable paths, symbols, or behaviors, state that plainly instead of fabricating findings.

## Examples
- **Positive:** `/doc-drift README.md` finds `README.md:47` claims `60 skills` while `skills/` contains `61` skill directories → reports `[Low] Unexplained deviation` with both `Design:` and `Code:` evidence and proposes `Design correction`.
- **Intentional deviation:** `docs/PLAN-telemetry.md:88` proposes a hook, while commit `a1b2c3d` switched to transcript ingestion → reports `[Medium] Intentional deviation` with `Record: commit a1b2c3d` and proposes `Design correction` (never `Code change`).
- **Clean:** all paths, flags, and behaviors in `docs/PLAN-export.md` match current source → outputs `## docs/PLAN-export.md` followed by `No drift detected.`

## Next step

After human review of the report: apply approved `Design correction` edits directly, or start `Code change` items with `/propose` / `tdd`.
