---
name: orca-issue
description: Repro-first incident workflow for bugs, runtime errors, regressions, incorrect behavior, and incidents. Triage → reproduce RED (do not fix before reproduction) → isolate root cause → surgical RED-to-GREEN fix → record the lesson. Trigger on /orca-issue, "handle this incident", "xử lý sự cố", "debug kỹ", or "lỗi này tái diễn".
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "2.0.0-personal"
  origin: "rheinmir/setup orca-issue 1.0.0 (+ obra/superpowers systematic-debugging), tái chế 2026-11-27 bỏ llmwiki/failure-flywheel/problem-tree"
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Skill: orca-issue — incident workflow

Two hard gates: **do not fix what you cannot reproduce**; **do not close until the repro passes**.

## Rules
- **Read the error VERBATIM before guessing** — the error message and stack trace are the cheapest evidence.
- **No repro, no fix** — every fix must trace back to saved RED evidence.
- **Not green, not closed** — an agent’s claim is not evidence.
- **One hypothesis per attempt** — change ONE thing per iteration, then rerun the repro.
- **After 3 consecutive failed fixes, stop** and suspect the wrong layer, component, or underlying assumption; do not try a fourth fix of similar scope.
- **Surgical** — touch only the isolated area; note adjacent code that could be cleaned up, but do not clean it up.
- **Proportionality** — an obvious one-line issue (typo, missing import) does not need the full process, but rerun the check and confirm green.

## HOW
1. **Triage** — Summarize the symptom in 1–2 sentences (what is wrong, where, and since when), quote the exact error, and classify severity (blocking / frustrating / cosmetic). If unclear, ask the user.
2. **RED reproduction** — create a test or script that reproduces the issue and returns FAIL; preserve the command and output as evidence. Follow the repository test layout and place temporary scripts in scratchpad. If reproduction fails (for example, a flaky issue), record the conditions tried and add logs/probes; do not guess at a fix.
3. **Isolate the cause** — use `impact-check` for the suspected area; use `git log -S`/`git bisect` for time-based regressions; read the actual code. State the result in one sentence: "root cause is X because Y."
4. **Fix RED→GREEN** — use `safe-change` if shared code is involved. Rerun the repro: it must be GREEN. Run the repository gate, then `verify-before-commit`.
5. **Record the lesson** (after the commit):
   - The commit message states the symptom + root cause.
   - If the repository has an incident/status location (`docs/STATUS.md`, `docs/reports/…`, issue tracker) → record a short note there, following repository conventions.
   - For a recurring issue or a non-obvious trap, save a `feedback`/`project` memory with `feedback`/`project` a **Why**.

## Failure boundaries
- If the symptom is unclear, clarify it.
- If the repro is still red after a fix, return to step 3.
- If the user requests a feature rather than an incident fix, switch to `/propose`.

## Next step

After the fix is green, use `/qc-code`, then `/verify-before-commit`.
