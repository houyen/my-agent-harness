---
name: plan
description: "Expand an APPROVED SPEC into an execution plan that an agent without context (subagent, opencode/Gemini, or headless CLI that cannot ask questions) can follow: exact file paths, interfaces between tasks, verbatim constraints, commands and expected output, and task briefs. Trigger on \"write a plan\", \"viết plan\", \"implementation plan\", \"plan thi hành\", \"prepare an agent brief\", or /plan. Do not use before a spec is approved (use /propose). Also recognize \"chuẩn bị brief cho agent\"."
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "2.0.0-personal"
  origin: "rheinmir/setup plan 1.0.0, tái chế 2026-11-27 bỏ llmwiki/orca dispatch/validator; 2026-12-23 nâng cấp 6b với Paraphrase First, 4 nhãn phản biện và not run (ý tưởng từ google/elephant-goldfish-model, Apache-2.0, viết lại); 2026-12-27 thêm Do not touch và check_files.py (ý tưởng từ rohitg00/ai-engineering-from-scratch, MIT, viết lại)"
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Skill: plan

If something is not in the PLAN, the executing agent does not have it. A low-cost agent encountering ambiguity may guess silently.

## WHAT
- **Trigger:** The SPEC is approved; the work has multiple steps or files; or it will be assigned to another agent (subagent, opencode, Gemini).
- **Non-goals:** Do not redesign (use `/propose`); do not use for a one-line fix.
- **Where to write:** Follow repository conventions (`CLAUDE.md`/`AGENTS.md`). By default, append `## Execution plan` to the SPEC, or use `docs/PLAN-<name>.md` if the SPEC exists only in chat.

## HOW
1. **Read the approved SPEC** — copy its `Shared constraints`, `FR-xxx`, `SC-xxx`, and `Steps` verbatim.
2. **Scope check** — if the SPEC covers multiple independent subsystems, split it into multiple plans, each independently runnable and testable.
3. **Write `### File structure` before splitting tasks** — list every file to create or edit and its responsibility. Inspect actual code to specify real paths and signatures.
4. **Split tasks as tracer bullets** — each task is a runnable vertical slice that can be verified on its own. Exception: for a mechanical codebase-wide change, use expand (add the new form) → migrate in batches → contract (remove the old form).
5. **Write each task using this template:**
   ```markdown
   ### Task N: <name>
   **Satisfies:** FR-001, FR-003
   **Files:** Create `a/b.ts` · Edit `c/d.ts:120-145` · Test `tests/d.test.ts`
   **Do not touch:** `db/migrations/` (omit when nothing nearby is at risk)
   **Interfaces:** Consumes <signature from prior task> · Produces <function name and input/output types for next task>
   **Depends:** Task 1 (or —)
   **Verify:** `<command; rc 0 means complete>`
   - [ ] Step 1: write the failing test (actual test code)
   - [ ] Step 2: run `<command>` → expect FAIL `<message>`
   - [ ] Step 3: minimal implementation (actual code)
   - [ ] Step 4: rerun → PASS
   ```
   Put every path in backticks and notes about it in parentheses: step 8 parses `Files` and `Do not touch`. Globs, `{a,b}` and a trailing `/` for a directory work. A `Do not touch` line above the first task covers the whole plan.
   Code-changing steps must include actual code; commands must be exact and include expected output. For new tests or config, state the expected behavior or values and cite the closest existing file when available. Use that reference for fixtures, imports, or structure. Review the diff and run the verification command before reporting completion. Follow existing patterns; do not opportunistically refactor.
6. **Self-review and fix in place:** (a) every `FR-xxx` is assigned to a task; (b) no placeholders: `TBD`, "handle errors appropriately", "write tests for the above" without code, "same as Task N"; (c) function/type names match across tasks.
6b. **Independent review** — only when the plan spans several subsystems, or goes to an agent that cannot ask questions. Give the plan and the repository to a reviewer that did not write it: a fresh session, a subagent, or another model. (Note two isolation tiers: a fresh session/subagent gives *parent-turn isolation*—no author conversation—but still reads repo `CLAUDE.md`/`AGENTS.md`; *instruction-file exclusion* is a separate check when testing strict self-containment.)
   - **Paraphrase first:** before listing findings, the reviewer writes two short sections (2–4 sentences each): **What this proposes** and **How the existing system works, per this plan**. If a section cannot be paraphrased from the plan alone, report it as a `Blocker`. A wrong paraphrase means the plan is unclear—never contest a comprehension gap.
   - **Findings only:** the reviewer reads the real code and returns findings only, each with `file:line`, the `FR-xxx`/`SC-xxx` affected, severity (`Blocker`/`Major`/`Nit`), and a command that shows the problem; it does not edit the plan.
   - **Failed reviewer:** if the review session errors, times out, or returns an empty response, retry once; if it fails again, record `not run`. Never count a failed or missing review as zero findings.
   - **Resolving findings (author):** classify each finding with exactly one label:
     - `PROPOSE FIX` — valid defect; fix the plan in place (a finding that requires a different scope or approach sends the work back to `/propose`).
     - `CONTEST` — inaccurate critique; **must** cite checkable evidence the reviewer could read (a file:line, symbol, or decision recorded in the plan). "This was intentional" is not evidence.
     - `ESCALATE` — the critique relies on facts outside every file the reviewer could read (such as an unwritten convention or verbal decision); hand it to the user rather than padding the plan solely to appease a zero-context reviewer.
     - `DECLINE` — `Nit` only; record and leave unchanged.
     Do not silently downgrade a severity; to dispute a severity, `CONTEST` it with evidence.
   - → Complete when every finding is resolved (`PROPOSE FIX`/`CONTEST`/`ESCALATE`/`DECLINE`) with no reviewer left `not run`, or the review is skipped with the reason stated.
7. **Task brief** (when assigning another agent) — one brief per task; copy the task and `Shared constraints` VERBATIM, do not summarize. Include: **what to do · completion condition (one measurable command) · prohibitions · budget · report**. Follow repo-specific dispatch rules (for example, `AGENTS.md` or worktrees).
8. **File check** — put this command in every brief, and run it yourself when the work comes back:
   `python3 ~/.claude/skills/plan/scripts/check_files.py <plan.md> --task N --base <commit before the task>`
   (no `--task` checks the whole plan). It compares the git changes with `Files` and `Do not touch`, and only warns unless `--strict` is given.
   → Complete when every `NGOÀI PLAN` (outside the plan) file is reverted by whoever changed it, added to the plan with a reason, or reported as someone else's earlier change, and every `CẤM` (forbidden) file is reported to the user. Exit code 2 means nothing was checked: fix the plan or the arguments.

## Reverse gate — /plan may reject the SPEC
STOP; do not write a partial plan if a requirement cannot map to a task, SPEC sections conflict or violate `Shared constraints`, the selected approach is impossible (file/API does not exist), or the plan would require inventing a function/type/file absent from the SPEC. Report ALL blockers together, quote the SPEC statement that caused each, then return to `/propose`.

## Examples
- A CSV export SPEC has FR-001..003 → create 3 tracer-bullet tasks, each with Files/Interfaces/Verify `pnpm test tests/export.test.ts` → copy each task verbatim into its opencode brief.
- Defining File structure reveals that the API selected by the SPEC does not exist → stop, report once, and return to `/propose`.

## Next step

Implement using `tdd`. Then → `/qc-code`.
