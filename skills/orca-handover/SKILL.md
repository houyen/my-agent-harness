---
name: orca-handover
description: "Create ONE self-contained .md handover so a fresh session (person or agent with no context) can continue immediately: unfinished work, justified priority order, measured evidence, costly pitfalls, and open non-blocking debt. Trigger on \"handover\", \"handoff\", \"bàn giao\", \"viết lại để phiên sau làm tiếp\", \"context cho session khác\", \"tôi sắp hết phiên\", \"ghi lại để mai làm\", or /orca-handover. Distinct from record-episode (semantic machine retrieval) and plan (execution brief for an approved, understood task): use orca-handover for unfinished, ambiguous work where order and rationale matter more than code steps."
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "2.0.0-personal"
  origin: "rheinmir/setup orca-handover 1.0.0, tái chế 2026-11-27 bỏ llmwiki index/log, đặt file theo quy ước repo"
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Skill: orca-handover

## WHAT

### Purpose and context
- **Purpose:** create ONE self-contained `.md` handover that lets a fresh session (with no context) continue immediately: unfinished work, justified order, measured evidence, pitfalls, and open debt.
- **Trigger (when to use):**
  - A long session is ending before the work is complete, and the next session will have **no context**.
  - An investigation uncovered a chain of findings, and the **resolution order** needs to be recorded before its rationale is forgotten.
  - Handing work to another person/agent while it is still **ambiguous** (no approved SPEC yet).
- **Non-goals (do NOT use when):**
  - The task is approved and its steps are clear → use `plan` (an execution brief for a headless agent).
  - You only need machine retrieval of "what happened in the previous session" → use `record-episode` (mem-rank).
  - Transferring worktree/terminal ownership to another agent → use `orca-cli` (full handoff).

### Mental model
`observed evidence (git log/status, repository gates) → remaining work → blocking dependencies → seven-section handover file → report its path`.

#### Principle — why this file is different from a summary

The reader has **no context**: no transcript and no knowledge of what was tried or why it was rejected. A summary says *what was done*; a handover must say *what to do next and why in that order*.

Three things determine whether this file is useful:

1. **Every claim needs a MEASUREMENT.** "Grep is unreliable" is an opinion. "Across 8 changed files: grep flagged 36, the graph found 25, and 21 overlapped, giving 15 false positives and 4 misses" is evidence — the next session can verify it rather than taking anyone’s word for it.
2. **The order needs a REASON, and blockers must be explicit.** A flat list may lead the next session to pick the easiest item first and hit an unfinished dependency.
3. **Pitfalls are the most costly omission.** If a costly mistake is not recorded, the next session will pay for it again.

### Input and output contract
| | Field | Required? | Meaning |
|---|---|---|---|
| In | session state (repository, unfinished work, findings) | yes | obtained through real commands, not memory |
| In | background concept or ADR | no | link it in "Read first" instead of copying it |
| Out | handover file at the location set by repo conventions (`CLAUDE.md`/`AGENTS.md`); default `docs/handover/DDMMYY-<name>.md` | yes | seven sections in the required order (see W03) |

### Rules and capabilities
- RULE-01 (MUST): **Measurements > adjectives.** Every statement of degree ("slow", "many", "severely broken") must include a number or be removed.
- RULE-02 (MUST): **Exact absolute paths or repository-relative paths** — the next session can copy/paste and run without guessing the directory.
- RULE-03 (MUST): **Do not repeat architecture** — link to existing concepts. A handover that repeats background grows too long to read.
- RULE-04 (MUST): **Record what is NOT verified** — "not measured" and "not cross-checked" are valuable facts; hiding them makes the next session build on assumptions.
- RULE-05 (MUST): **The "Tried and REJECTED" section is mandatory** — it is the easiest section to forget and the most costly to omit.
- RULE-06 (MUST): **Do NOT copy the transcript.** A handover is a synthesis, not a log. More than 200 lines suggests copying rather than synthesizing.
- RULE-07 (MUST): Anti-pattern: writing "continue unfinished work" without stating **what is unfinished, in which file, and at which line**.
- Capabilities: inspect repository state and run local health gates (read-only); write one file to the wiki plus index and log.

### Failure boundaries
- If a number cannot be reproduced by a command, do not invent it: state **not verified** (a valid partial result).
- If the task is already clear and approved, **clarify**/switch to `plan`; if only machine retrieval is needed, use `record-episode`.
- If the file is not self-contained (requires questions, has a wrong path, or says "as discussed above"), it **fails** W05; fix and recheck.
- Over 200 lines suggests transcript copying; shorten it.

## HOW

### Main workflow
| Step | Type | Inputs | Action | Outputs/exit | Failure/next |
|---|---|---|---|---|---|
| W01 | deterministic | repository | Gather evidence BEFORE writing (`git log`, `git status`, repository gate if quick) | real measurements | if not reproducible → write "not verified" |
| W02 | judgment | remaining work | Identify blockers (what breaks if B is done before A?) | step 0 + justified order | if unrelated → say "order is flexible" |
| W03 | effect | W01–W02 | Write a seven-section handover file | handover file | — |
| W04 | judgment | each item | Estimate time in concrete units | ⏱ per item | — |
| W05 | judgment | file | Check it is self-contained (exact paths, measurement scope stated, no "as above") | file passes | missing detail → fix and repeat W05 |
| W06 | effect | file | Report its path; if the repository has a status file (`docs/STATUS.md`...), add a pointer line | path | — |

Detailed steps (source of truth for W01–W06):

#### 1. Gather evidence BEFORE writing (do not rely on memory)

```bash
git log --oneline -15
git status --short
<repo verification command> 2>&1 | tail -5   # if quick, e.g. pnpm verify
```

Every number in the file must come from a command actually run in this session, not a later estimate. If a number cannot be reproduced, **mark it as not verified**; do not round it into a fact.

#### 2. Identify blockers

For each remaining item, ask: *what breaks if B is done before A?* If there is a concrete answer, A is **step 0**; state the consequence of skipping it. Otherwise, the order is flexible; say so.

#### 3. Write the handover file

Save it where repository conventions specify (`CLAUDE.md`/`AGENTS.md`); default `docs/handover/DDMMYY-<name>.md`. Do not combine it with a plan/spec: a plan is a proposal awaiting approval, while a handover records work already in progress; they have different lifecycles.

Use these seven sections in this order:

| Section | Required content |
|---|---|
| **Read first** | 1–2 links to background concepts or ADRs. This file says only *what to do next*; do not repeat architecture |
| **Next work** | Number the items. For each: evidence · why it is in this position · ⏱ estimate · risk. Mark blocking steps **BLOCKER** |
| **Small cleanup items** | Can be done anytime; combine into one estimate |
| **Open non-blocking debt** | Table: item · status. Include items that are **not yet measured** |
| **Pitfalls** | Number them. For each: symptom → cause → consequence if it recurs |
| **Tried and rejected** | Rejected approaches + **reason**. Without this section, the next session may retry them |
| **Origin** | Sources, commits from this session, related concepts |

#### 4. Estimate time in concrete units

`~30 minutes` · `~2 hours` · `half a day` — Do not use "a little" or "pretty quickly." A rough estimate is better than a vague one: seeing "half a day" tells the next session not to squeeze it into the last 20 minutes of the day.

#### 5. Check that the file is self-contained

Reread it and ask: **could someone who did not attend this session get started?** Anything that requires a follow-up question is missing. In particular, check:

- Are file paths **exact** (copy/paste works)?
- Does each number say **what it measures**? ("across 8 changed files", rather than "across a few files")
- Does it say "as discussed above" without any accessible context?

#### 6. Report back

Give the user the file path. If the repository has a status file (`docs/STATUS.md` or equivalent), add a line pointing to the handover.

### Branches
| ID | Kind | Guard | Behavior | Skip / failure | Rejoin |
|---|---|---|---|---|---|
| B01 | capability_optional | repository has a quick gate | run it in W01 and record the result as evidence | unavailable → skip | W02 |
| B02 | capability_optional | repository has a validator | run `index_sync` to pass in W06 | unavailable → skip | end |

### Validation and stopping
W05 self-review is the gate: someone who did not attend the session must be able to start. The "Tried and REJECTED" section is mandatory; every degree adjective needs a number. Stop when the file is registered in the index and log.

### Examples
- **Positive:** the session ends while comparing `travel-policy.yaml` ↔ `install-harness.sh` → W01 captures the actual discrepancy (`install-harness.sh:128` versus `travel-policy.yaml:71`), W02 marks it as blocking step 0; the file contains all 7 sections + ⏱ ~1 hour; register it in the index + log (see the sample opening below).
- **Boundary/failure:** If the user asks for a handover for a task with an approved SPEC and clear steps, use `plan`. If a draft says "grep is slow" without a number, RULE-01 requires a measurement or removal.

#### Example of a sufficient opening

```markdown
### 0. `travel-policy.yaml` must match `install-harness.sh` — BLOCKER for all following work

Evidence of the current mismatch:
    install-harness.sh:128   cp fdk/tools/build-capabilities.py → ~/.claude/hooks/
    travel-policy.yaml:71    build-capabilities.py → TIER 3 FRAMEWORK-ONLY

The installer copies it down. The contract says it stays in place.
Consequence if skipped: every answer about "what is travel" remains cross-check-unverified.
⏱ ~1 hour for the validator to compare both sides.
```

After reading, the next session knows where the mismatch is, how to prove it, what is lost by skipping it, and how long it should take.
