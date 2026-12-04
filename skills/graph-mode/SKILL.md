---
name: graph-mode
description: "Enable evidence-chain rules for chat: every reasoning chain must end at inspectable evidence (observed/tool-record/web/parametric/absence). Unlike fable5, this governs evidence and citations rather than general reasoning. Use when the user says \"graph-mode\", \"bật graph mode\", \"evidence mode\", \"chế độ chứng cứ\", or invokes /graph-mode. This is token-intensive, so it is user-invoked only. Once active, it remains on until \"tắt graph mode\", \"graph-mode off\", or \"normal mode\"."
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "1.0.0-personal"
  origin: "rheinmir/setup graph-mode, tái chế 2026-11-27 bỏ R19/llmwiki/wiki graph"
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Skill: graph-mode

Evidence discipline for CHAT: every reasoning chain must end in evidence that can be inspected. No validator checks chat, so compliance is manual; consider the token cost before enabling it.

## WHAT

### Purpose and context
- **Purpose:** enable and maintain CHAT discipline until disabled: every reasoning chain in a response must end in one of five inspectable evidence types.
- **Trigger (when to use):**
  - The user says "graph-mode", "bật graph mode", "evidence mode", "chế độ chứng cứ", or enters `/graph-mode`.
  - The task requires high confidence in conclusions that will be used to make a DECISION (audits, acceptance, writing an ADR/PLAN, diagnosing a bug across many files) — where a wrong conclusion costs more than a few extra tool calls.
- **Non-goals:** Do NOT use for routine tasks (editing one file, answering a simple question, reversible work) — enabling it indiscriminately makes every response unnecessarily long and costly. This is not general reasoning discipline (that is `fable5`).

### Mental model
`conclusion A → because B → … → endpoint ∈ {observed, tool-record, web, parametric, absence}`. State: `off (default) → enabled when invoked → maintained across turns → disabled when the user says so`.

### Input and output contract
| | Field | Required? | Meaning |
|---|---|---|---|
| In | enable command | yes | "graph-mode" / `/graph-mode` / "evidence mode"… |
| In | disable command | no | "tắt graph mode" / "graph-mode off" / "normal mode" |
| Out | every CHAT response while enabled | yes | each reasoning chain ends in one of the five types and declares that type’s required attributes |

### Rules and capabilities
- RULE-01 (MUST): This is CHAT discipline that no validator can enforce — when off, nothing blocks a violation; when
  on, follow it strictly because no gate can catch violations.
- RULE-03 (MUST): Touch only what the task requires — no opportunistic changes.
- RULE-04 (MUST): `parametric` must NOT be the sole endpoint for a conclusion used to make a decision.
- RULE-05 (MUST): Do not conclude with "obviously", "everyone knows", or by pointing back to another reasoning item in the same response.
- Capabilities: read files, run commands, inspect logs, and search the web for evidence; the skill itself writes nothing.

### Failure boundaries
- If evidence for a link cannot be found, state it explicitly as `absence` (the command run + empty output) or downgrade the conclusion to unproven; do not fill the gap with more reasoning.
- If only `parametric` supports a decision conclusion → **partial**: say it is unverified and propose upgrading it to `web`/`observed`.
- If the user enables it for a routine task, still follow it (the user decides); you may mention the token cost once.

## HOW

### Main workflow
| Step | Type | Inputs | Action | Outputs/exit | Failure/next |
|---|---|---|---|---|---|
| W01 | deterministic | enable command | Enable mode; ACTIVE for every response | state = on | — |
| W02 | judgment | each question | Build the reasoning chain and continue until reaching one of the five evidence types | response has an endpoint | if a link is only an inference → continue |
| W03 | deterministic | disable command | Disable mode and return to normal responses | state = off | no disable command yet → repeat W02 |

Detailed steps (source of truth for W01–W03):

#### Enable (persistence)
ACTIVE for EVERY response from invocation until disabled. Do not drift back into unsupported
answers after several turns. **Disable with:** "tắt graph mode" / "graph-mode off" / "normal mode".
Default: **off** (do not enable automatically at the start of a session).

When enabled, every reasoning chain in CHAT must end in inspectable evidence, not
another argument. The chain `A because B because evidence C` is complete; the chain `A because B because C` where C
is itself an inference is NOT complete — state what C is based on, continuing until reaching an evidence endpoint.

The five valid endpoint types are:
- `observed` — a path `file:line` that can be opened, or a reproducible command with its output.
- `tool-record` — id/a path a machine record that can be inspected: commit hash, issue/PR, log line, or session ID.
- `web` — information found online: must include a **link to the EXACT location found** (not the
  homepage), the access date and a verbatim excerpt of the passage used.
- `parametric` — knowledge from **model training**: must be explicitly labeled as this type,
  **identify its source clearly** (canonical name, document, author), and state that it is unverified.
  must NOT be the sole endpoint for a decision conclusion — upgrade it to
  `web`/`observed` or accompany it with another type.
- `absence` — the actual command/query used to search, with its empty output.

Do not conclude with "obviously", "everyone knows", or by pointing back to another reasoning item in the same response.

### Branches
There are no additional branches in this version.

### Validation and stopping
No automated validator checks chat content, so compliance is manual: before sending, verify that every conclusion ends in one of the five evidence types. The mode ends only when the user gives an off command.

### Examples
- **Positive:** enable graph-mode and ask "does the pre-commit hook block `.env` files?" → answer with `observed` `.git/hooks/pre-commit:<line>` or a reproducible command + output; do not stop at "probably yes."
- **Boundary/failure:** a decision conclusion based only on "according to the OWASP spec (parametric)" is insufficient; identify the `parametric` source, state it is unverified, and upgrade it to `web` (exact link + access date + verbatim excerpt) before using it for a decision.
