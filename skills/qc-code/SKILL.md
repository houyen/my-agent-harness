---
name: qc-code
description: >-
  Review code as a senior engineer with 10 years of experience. Cover security, performance,
  naming, and logic. Score each out of 10, name its most serious issue, and explain the fix.
  Give a single pass or needs-fixes verdict. Check null, empty, negative values, overflow,
  off-by-one errors, and races. Add a permanent qc-* reproduction test for each logic bug.
  Trigger on "qc code", "review code", "soi code", "chấm điểm code",
  "kiểm tra chất lượng code", or "/qc-code". The built-in /code-review is a general review.
  /qc-code adds four scored sections, a verdict, and reproduction tests.
  Review the current diff by default and use a specified file when requested.
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "2.0.0-personal"
  origin: "rheinmir/setup qc-code 1.0.0, tái chế 2026-11-27 bỏ qc-verdict.json/grounding-check/qc-regression; 2026-11-30 thêm Tầng 1 đúng yêu cầu (obra/superpowers, MIT); 2026-12-23 nâng cấp 1a và Receiving a review với 4 nhãn phản biện và not run (ý tưởng từ google/elephant-goldfish-model, Apache-2.0, viết lại)"
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Skill: qc-code

## WHAT

### Purpose and context
- **Purpose:** senior-style code review across security · performance · naming · logic — each scored out of 10 with the most severe issue and a fix — create a RED reproducer test for every logic bug, then give an advisory `PASS`/`NEEDS FIX` verdict.
- **Trigger (when to use):**
  - The user wants a senior review before finalizing: "review code", "soi code", "chấm điểm code".
  - Before committing a significant change and before `verify-before-commit`.
- **Non-goals:** Do NOT use to handle an existing incident (use `/orca-issue` — repro-first) or perform a full security audit (`/security-review`). This is not a general `/code-review`; do not default to the whole codebase; the verdict does not block a commit.

### Mental model
`scope (diff from base | user-specified file) → four scored sections → finding [category][severity] → logic bug → RED qc-* test → prose verdict → test added to project and run with existing runner`. LLM review is manual; tests remain in the repository to prevent regressions.

#### Review scope (default = current diff)
By default, review **changes since the base** (`git diff` from the original commit/branch) — appropriate before a commit, fast, and focused on recent work. If the user specifies files/directories, review those. Do NOT default to the whole codebase (slow, token-intensive, mostly unchanged).

### Input and output contract
| | Field | Required? | Meaning |
|---|---|---|---|
| In | scope | no (default = diff from base) | user-specified file/directory |
| In | project test runner | required if there is a logic bug | existing pytest/vitest/jest |
| In | original requirement | no | spec, ticket, or user description; if present, perform Layer 1 first |
| Out | Layer 1 result | when original requirements exist | `MET` / `MISSING` / `EXTRA` for each, with file:line |
| Out | four-section report | yes | each section: score/10 · most severe issue · fix; performance also lists the 3 slowest points; naming includes a rename table |
| Out | test `qc-<slug-bug>` | for each logic bug | placed in the project’s standard test directory and RED on the current code |
| Out | verdict `PASS` / `NEEDS FIX` | yes | advisory, with required fixes listed |

### Rules and capabilities
- RULE-01: **Separate expensive from cheap:** LLM review (this skill) is manually invoked / an optional workflow step. Generated tests run automatically through deterministic hooks. NEVER call an LLM from a hook (overstack hook-0-token principle).
- RULE-02: **Verdict is advisory; deterministic tests are the hard gate** — never let the LLM verdict block a commit.
- RULE-03: **Avoid overlap:** `/code-review` built-in = general review · `/security-review` = security review · `/orca-issue` = repro-first incident investigation. `/qc-code` = four scored senior-review sections plus reproduction tests.
- RULE-04: **Review has unknowns?** If a finding depends on something uncertain (production config, unseen runtime behavior), state that it is unchecked and explain how to verify it; do not assert it as fact.
- RULE-05: Security is a trust boundary — do not cut corners here.
- RULE-07: **Two layers, in order.** Layer 1 asks "does the code meet the requirements?" (missing, extra, or incorrect behavior). Layer 2 (the four sections below) asks "is the code good?" If Layer 1 finds `MISSING`, stop; do not score the four sections because scoring code that does the wrong thing is pointless. If no original requirement exists, skip Layer 1 and say so.
- RULE-06: Assign exactly ONE category + ONE severity to each finding; severity follows its actual IMPACT.
- Capabilities: read diffs/code; write test files into the project; run its existing test runner. No network.

### Failure boundaries
- If the base/scope cannot be determined → **clarify** (ask for file/branch); do not default to the whole codebase.
- If the project has no standard test directory → **partial**: say so and place the test next to the source file; do NOT guess the structure.
- If a finding depends on an unknown, say it is unchecked; do not assert it.

## HOW

### Main workflow
| Step | Type | Inputs | Action | Outputs/exit | Failure/next |
|---|---|---|---|---|---|
| W01 | deterministic | base or user-specified file | Determine scope with `git diff <base>..HEAD --stat`, read the code and the project standards that apply | scope + standards read | ambiguous → clarify |
| W02 | judgment | code | Score the four sections and assign category/severity (13-category map) | all four sections have three required parts | — |
| W03 | effect | bug logic | Create a `qc-*` reproducer test for each bug | runnable RED test | if not RED → bug is unproven; downgrade to a suspicion |
| W04 | judgment | W02–W03 results | Conclude PASS / NEEDS FIX | verdict + required-fix list | — |
| W05 | effect | test | Add tests to the project and run with the existing runner | test in repository | no test directory → next to source; report clearly |

Detailed steps (source of truth for W01–W05):

#### Steps
1. **Determine scope** — `git diff <base>..HEAD --stat` (or use the user-specified file). Read code within that scope.
1a. **Load the project's standards.** Read the conventions that apply to the changed files (`CLAUDE.md`, `AGENTS.md`, style or architecture guides they point to) before judging, and cite the rule when a finding breaks one. If the session that wrote the code is also reviewing it, prefer a fresh session or subagent given only the requirement, the diff, and these standards; if that is not possible, say so in the report. Note two isolation tiers: a fresh session/subagent provides *parent-turn isolation* (no author conversation), not *instruction-file exclusion* (it may still read repo `CLAUDE.md`/`AGENTS.md`). If a delegated reviewer errors, times out, or returns empty, retry at most once; if it fails again, record `not run`—never treat a failed reviewer as zero findings or `PASS`. → Complete when the standards read are listed, or "none found" is stated.
1b. **Layer 1: requirement correctness.** If an original requirement exists (spec, ticket, user request), list each requirement and compare it with the diff: `MET` / `MISSING` / `EXTRA`, with file:line on each row. If any is `MISSING`, report it and stop before step 2. If no original requirement exists, write "Layer 1 skipped: no original requirement" and continue. → Complete when every requirement has a label.
2. **Layer 2: score the four sections** (below). Each section needs **score/10 · most severe issue · fix**. → Complete when all four include all three parts.
3. **Logic section: create a reproducer test** for each bug (see "Logic & bug" below). → Complete when each bug has a runnable RED test.
4. **Conclude** — `PASS` (proceed) or `NEEDS FIX` (list required fixes before passing). → Complete when the verdict is clear and required fixes are listed when needed.
5. **Add tests to the project** (see "Add tests" below).

#### Four sections

##### 1. Security — score/10 · most severe issue · fix
Review for: **SQL injection** (string concatenation in queries instead of parameterization) · **XSS** (unescaped output, `innerHTML`/`dangerouslySetInnerHTML`) · **exposed API keys / secrets** (hard-coded keys, secrets in logs/repository) · **input validation** (unchecked external input) · **authorization** (missing authorization checks, IDOR). This is a trust boundary — do not cut corners here.

##### 2. Performance — score/10 · most severe issue · fix · 3 slowest points
Review for: **query N+1** (a loop calls the database for each item instead of issuing one query) · **unnecessary nested loops** (O(n²) when O(n) is sufficient) · **silent memory leak** (listeners/timers not removed, references retained forever, unbounded caches). **List the 3 slowest points** and how to optimize each (include complexity estimates: O(?), number of round trips).

##### 3. Naming & readability — score/10 · most severe issue · rename table
Review for: **whether the name accurately describes its function** (a `getUser` function that writes to the database, a meaningless `data` variable) · **consistent conventions** (mixed camelCase/snake_case, inconsistent singular/plural). **Return a table:**

| Old name | New name | Reason |
|--------|---------|-------|
| `d` | `dueDate` | a one-letter name conveys nothing |

##### 4. Logic & bugs — score/10 · most severe issue · REPRODUCE each bug with a test
Review for: **edge case** (null · empty · negative numbers · overflow · `bool`-as-`int` or type boundary) · **off-by-one & boundary conditions** (`<` vs `<=`, last index, exact-multiple / last-page boundary) · **race condition** (shared state, interleaved awaits, non-atomic read-then-write). For each bug found, **write a RED test case that reproduces it** (prove the bug exists rather than merely suspecting it). A RED test is evidence; the verdict is an opinion.

#### Map of 13 issue categories (gstack) + severity

Assign exactly ONE category + ONE severity to each finding, using `[<category>][<severity>] <description> — <fix>`. Review the 5 CRITICAL categories first:

| # | Category (CRITICAL) | What to inspect |
|---|---|---|
| 1 | SQL & data safety | String concatenation in queries (even after `.to_i`) instead of parameterization; non-atomic check-then-set (TOCTOU); database writes that bypass model validation; N+1 queries without eager loading. |
| 2 | Race condition & concurrency | Read-check-write without a unique constraint; find-or-create without an index → concurrent calls create duplicates; status transitions without atomic `WHERE old_status=?`; rendering raw HTML from user data (XSS). |
| 3 | LLM output trust boundary | LLM-generated values (email/URL/name) stored without format validation; structured output without type/shape checks; fetching an LLM-generated URL without an allowlist (SSRF); unsanitized LLM output in a knowledge base (stored prompt injection). |
| 4 | Shell injection | `subprocess`/`os.system` with `shell=True` plus string interpolation — use an argument array; unsandboxed `eval`/`exec` on LLM-generated code. |
| 5 | Enum & value completeness | Adding an enum/status/tier value → you MUST inspect code outside the diff: every consumer switch/filter/sibling-value display, every `%w[]` allowlist, and every `case/if-elif` chain. A single missing consumer is a silent bug. |

8 INFORMATIONAL categories (review later; often suitable for auto-fixes): **async/sync mixing** (blocking sync call in `async def`, `time.sleep` instead of `asyncio.sleep`) · **column/field-name safety** (ORM query column name differs from schema → silently empty result) · **LLM prompt** (0-indexed list in prompt, prompt declares tools that do not match code, duplicated limits drift) · **type coercion** (value changes type across Ruby→JSON→JS boundary; hash/digest input type not normalized) · **view/frontend** (inline styles reparsed on each render, O(n·m) lookup in view, application-side filter instead of `WHERE`) · **time-window safety** ("today" does not cover 24 hours; two features use different time buckets for the same data) · **completeness gaps** (80–90% implementation when 100% needs little extra code; missing negative test branches) · **distribution & CI/CD** (workflow tool version differs from project, hard-coded secret, mismatched `v1.2.3` vs `1.2.3` tag, non-idempotent publish).

If a finding does not fit one of the 13 categories above (for example, backend algorithmic complexity like an O(n·m) loop, pure naming, or general boundary logic), use its section label (`[performance]`, `[logic]`, `[naming]`, or `[security]`) rather than forcing an unrelated tag such as `[view/frontend]`.

**Severity** (distilled from awesome-skills/code-review-skill): `[blocking]` = must be fixed before merge · `[important]` = should be fixed; discuss if you disagree · `[nit]` = minor, author’s discretion · `[suggestion]` = an alternative worth considering, not required. CRITICAL categories tend toward `blocking/important`; INFORMATIONAL categories tend toward `nit/suggestion`, but severity follows the finding’s actual IMPACT rather than being assigned mechanically by category.

#### Conclusion (verdict)
Choose one and explain why:
- **PASS** — no severe issue in any section; may proceed.
- **NEEDS FIX** (`CẦN SỬA` in Vietnamese) — list **specifically** what must be fixed before passing (prioritize security and logic with RED tests before naming).

> **The verdict is ADVISORY — the person decides; it does not block commits.** Reproducer tests (red→green) are the hard gate. Do not let the user assume "qc-code PASS = completely safe"; it is a senior review, not proof.

#### Add reproducer tests to the project
For each test in the logic section:
- **Place it in the project’s standard test directory** — discover it from: `tests/` · `test/` · `__tests__/` · file `*_test.py` · `*.spec.ts` · `*.test.js` beside the source. If none exists, say so and place the test next to the source file; do NOT guess the structure.
- **Name it `qc-<slug-bug>`** (e.g. `qc-off-by-one-pagination`) to distinguish tests generated by qc-code.
- **Run it with the project’s existing runner** (pytest/vitest/jest) — do not add a new test framework.
- The test MUST be red before the fix (reproduction) and green after it (evidence). If the bug returns, the test turns red again (regression protection).

### Branches
| ID | Kind | Guard | Behavior | Skip / failure | Rejoin |
|---|---|---|---|---|---|
| B01 | user_optional | user specifies file/directory | review that scope instead of the diff | — | W02 |
| B02 | conditional_required | logic section finds a bug | W03 creates a RED test for each bug | no bug → skip W03, W05 | W04 |
| B03 | user_optional | I am the recipient of a finding (from a person, LLM reviewer, including /qc-code) | follow "Receiving a review — verify before fixing" (Reference) | finding is wrong → respond technically with evidence | fix one item at a time and test each |

### Validation and stopping
Deterministic: `qc-*` tests are red before the fix and green afterward. Judgment: scores and verdict (advisory). Stop when all four sections have their three parts and every bug has a RED test.

### Examples
- **Positive:** "qc code" on a diff adding `paginate()` → score all four sections; logic review finds off-by-one `<` at `api/paginate.py:42` → `qc-off-by-one-pagination` test is RED; verdict `NEEDS FIX` with required fixes pointing to the test and `file:line`.
- **Boundary/failure:** project has no `tests/` → put the test beside the source file and report that clearly.

### Reference — Receiving a review — verify before fixing

The reverse workflow applies when I receive a finding (from a person, an LLM reviewer, or even /qc-code itself). A finding is a CLAIM, not yet a fact (distilled from `obra/superpowers` receiving-code-review):

1. **Read all feedback before reacting** — restate the request in your own words; if anything is unclear, ASK before fixing any item (items may be related; partial understanding leads to incorrect fixes).
2. **Verify the claim against actual code** — run or read the cited location: is the claim true in THIS codebase, would the suggested fix break anything, and is there a reason the current code exists?
3. **Classify and act on each finding (four labels)** — assign exactly one label before editing:
   - `PROPOSE FIX` — defect confirmed in actual code; fix it.
   - `CONTEST` — finding is inaccurate; **must** cite checkable evidence the reviewer could read (file:line, symbol, test, or recorded spec). "This was intentional" is not evidence.
   - `ESCALATE` — finding is wrong only because the deciding fact lives outside every file the reviewer could read (e.g., an unwritten team rule or verbal decision); hand it to the user instead of adding noise solely to satisfy a zero-context reviewer. If you cannot verify a claim, say plainly: "unable to check because X is missing."
   - `DECLINE` — `[nit]`/`[suggestion]` only; record and leave unchanged.
   Do not silently ignore a finding, do not silently downgrade a severity (`[blocking]` → `[nit]` requires a `CONTEST` with evidence), and do not contest a genuine comprehension gap in comments, docs, or naming.
4. **Fix one item at a time and test each** — do not batch changes and hope.
5. **Do not perform agreement theater** — "You're absolutely right!" / praising feedback instead of acting is a sign of blind compliance. Acknowledge the technical point or begin the work; do not perform.

Blind compliance with a wrong review creates a new bug that looks "reviewed" — one of the hardest bug classes to suspect.


## Origin
- Derived from the 2026-07-15 user request for four review sections, generated tests, and an automatic hook. The user chose option 3, manual LLM review plus a deterministic test hook, scoped to the current diff.
- **Absorb 2026-07-17 (adapt_mode: dissolve, T-260717-02):** the map of 13 issue categories comes from `garrytan/gstack` (`review/checklist.md`); severity comes from `awesome-skills/code-review-skill`; receiving-review guidance comes from `obra/superpowers` (`receiving-code-review`). The source was inspected with a shallow clone in `scratchpad/`. No source files were vendored.

## Next step

PASS → `/verify-before-commit`. NEEDS FIX → fix it and rerun `/qc-code`.
