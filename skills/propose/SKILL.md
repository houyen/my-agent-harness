---
name: propose
description: Write a feature/change SPEC BEFORE coding, then STOP for approval. Restate the request, describe impact and trade-off options, assign IDs to FR/SC, and state assumptions. Trigger on "propose", "write a spec", "viết spec", "propose before implementation", "đề xuất trước khi làm", or /propose. Do not write code or an execution plan (use /plan).
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "2.0.0-personal"
  origin: "rheinmir/setup propose 1.0.0, tái chế 2026-11-27 bỏ llmwiki/archify/validator"
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Skill: propose

## WHAT

- **Purpose:** agree on the design with the approver before spending effort on implementation. The SPEC is for a PERSON to approve or reject; the code-level plan belongs in `/plan` after approval.
- **Trigger:** a new feature/endpoint/component; a change to shared code; or ambiguous scope with multiple valid interpretations.
- **Non-goals:** do not write code; do not write TDD steps or line-level paths (use `/plan`); do not interview the user unless asked.

### Where to write the SPEC
1. If the repository defines conventions in `CLAUDE.md`/`AGENTS.md` (e.g. `docs/PLAN-<name>.md`) → follow them.
2. Otherwise → `docs/PLAN-<tên-kebab>.md`.
3. For a small task or if the user wants it in chat, present the SPEC in chat without creating a file.

## HOW

1. **Read the context before writing** — `CLAUDE.md`, `AGENTS.md`, `docs/STATUS.md` or equivalent, related plans/ADRs, and project memory. Summarize them in `## Context` and cite paths.
2. **List unknowns** — ask "what do I NOT know yet to do this correctly?" Check five areas: the requester’s implicit intent; undocumented conventions; real data shapes; runtime environment (version, env, permissions); and what changed since the documents were written.
3. **Separate facts from decisions:**
   - Facts that one command, file read, or grep can establish: look them up; do not ask.
   - Low-risk decisions: choose a default and label it `(default)`.
   - A risky decision that must be rechecked → use `(default, recheck later)` and record it in `## Open debt`.
   - A decision where a wrong choice could damage architecture or users → `[NEEDS CLARIFICATION: <specific question>]`. This includes authentication/authorization; what data is stored, where, for how long, and who can read it; money/limits; legal/compliance issues; and trust boundaries (external input).
4. **Write the SPEC** with these sections:
   - `## Request` — restate the request in one sentence.
   - `## Context` — from step 1.
   - `## Shared constraints` — copy verified values VERBATIM (versions, required gates, naming conventions, repository rules). Every later task must carry this section.
   - `## Patterns to follow` — the existing file:line that new code must copy, and any legacy pattern in the same area that it must NOT copy, with the reason. Search results do not show which of two patterns is current: check recent commits or ask. If the area has no precedent, write "No existing pattern."
   - `## Impact` — every file/function/module that must change (use `impact-check` for shared symbols). If none, write "No impact on existing code."
   - `## Side effects` — features/behaviors that could break.
   - `## Out of scope` — non-goals; without this section, scope can drift.
   - `## Options` — 2–3 materially different options, each with its tradeoffs, and which one is selected and why. Never choose silently.
   - `## Functional requirements` — `**FR-001**: The system MUST …` (stable IDs for `/plan` traceability).
   - `## Success criteria` — measurable `**SC-001**: …` statements describing user outcomes; record machine commands (test/verify) as evidence for each SC, not as replacements for it.
   - `## Assumptions` — every filled-in value, labeled `(default)` or `[NEEDS CLARIFICATION]`.
   - `## Open debt` — each `(default, recheck later)`: the chosen value, what to verify, and when.
   - `## Steps` — a task-level `- [ ]` checklist, without implementation detail.
5. **Self-review and fix in place:** (a) each user request maps to exactly one task; (b) no remaining `TBD`/`TODO`/"handle as appropriate"/"same as task N" (or their Vietnamese equivalents); (c) use one consistent name for each concept throughout.
6. **STOP.** Present the SPEC (or its file path) and wait for approval. If `[NEEDS CLARIFICATION]` remains, ask one question at a time and put the recommended option first.
7. **After approval** → suggest `/plan` for multi-step work or work assigned to another agent; implement a small change directly.

## Failure boundaries
- An unanswered `[NEEDS CLARIFICATION]` means the SPEC is not approved.
- Do not code before the user approves.
- If the user says "just guess" for a `[NEEDS CLARIFICATION]`, deliberately downgrade it to `(default)` and record it in `## Open debt`.

## Examples
- "Add a button to export the chart as a PDF" → SPEC `docs/PLAN-export-pdf.md` with affected code under `web/src/...`, server-rendered and client-rendered options with trade-offs, FR-001..003, observable success criteria, and button color marked `(default)`. Stop for approval.
- "Let other people view my chart" → ask who can view it and whether the link expires before treating the SPEC as complete.

## Next step

Approved SPEC → `/plan` (if assigning another agent) or implement directly with `tdd`.
