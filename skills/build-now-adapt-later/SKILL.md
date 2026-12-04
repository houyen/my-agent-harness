---
name: build-now-adapt-later
description: When a task is blocked by missing or unverified information (an undocumented protocol, unknown API shape, or value only real hardware/production can confirm), build everything that does not depend on the unknown and quarantine it behind one adapter boundary with best-guess defaults, a verified flag, and a conformance/adaptation kit. Trigger when the user says "build what we can now", "làm những gì có thể trước", "wrap the unknowns", "isolate/quarantine the unknown parts", "don't block on missing info", "adapter so we can swap later", "ready to adapt", or invokes /build-now-adapt-later. Also applies when a spec has ⚠️ "to be verified" items but most work does not depend on them.
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "1.1.0-personal"
  origin: "rheinmir/setup build-now-adapt-later 1.0.0, tái chế 2026-11-27 bỏ Output Report llmwiki"
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# Skill: build-now-adapt-later

Ship the certain part now; isolate the uncertain part so it costs one file to finalize later.

## WHAT

### Purpose and context
- **Purpose:** when missing or unverified information blocks a task, build everything that does NOT depend on the unknown and quarantine the unknown behind ONE adapter boundary, so adapting later requires changing one file.
- **Trigger (when to use):** A task contains some facts you cannot pin down yet (undocumented byte layout, unconfirmed
  port/endian, an external API you can't call yet, a value only real hardware or production
  reveals) — BUT most of the work doesn't truly depend on those facts. Don't stall the whole
  project waiting, and don't scatter guessed values across the codebase. Draw one boundary.
- **Non-goals:** Do NOT use when the unknown is the whole task (e.g. "we don't know what to build"), or when
  the unknown is cheap to resolve right now (then just resolve it). Also: never present a guess as verified, and do not abstract what is already certain "just in case" (over-engineering).

### Mental model
> Everything that depends on a stable **domain contract** is built and tested now.
> Everything that depends on an **unknown** lives behind one adapter, defaulted to a
> documented best-guess, flagged `verified:false`, and swappable in a single edit.

`unknowns (⚠️ + source-of-truth) → stable contract (no ⚠️) → quarantine (1 config + 1 adapter, verified:false) → complete the core against the contract → mock the same contract → Adapt-kit (checklist + conformance) → guard boundary`.

### Input and output contract
| | Field | Required? | Meaning |
|---|---|---|---|
| In | task + spec with ⚠️ "to be verified" items | yes | most of the work does not depend on the unknowns |
| In | best-guess documentation for each unknown | no | if missing, the default must still cite its source and fail safe |
| Out | contract (domain types/interface) | yes | contains no ⚠️ values |
| Out | config + adapter quarantine | yes | all unknowns, `verified: false`, and a source for each `ASSUMPTION` value |
| Out | core + mock running E2E today | yes | build and test against the contract |
| Out | `ADAPT-CHECKLIST` + conformance tests/vectors | yes | gate before setting `verified:true` |
| Out | handoff | yes | what was built and verified, what remains guessed, and the one-file path to resolve each ⚠️ |

### Rules and capabilities
- RULE-01 (MUST): The adapter + its config are the ONLY places an unknown lives. Same guess in two files = a leak.
- RULE-02 (MUST): Every guess is flagged AND sourced. NEVER present a guess as verified, in code or in prose.
- RULE-03 (MUST): Default behavior under `verified:false` must be **fail-safe**, not optimistic — assume the guess
  is wrong until conformance proves otherwise (especially for anything physical, financial, or destructive).
- RULE-04 (MUST): Quarantine only what is genuinely unknown. Don't abstract certain things "just in case" — that's
  over-engineering, not isolation.
- RULE-05 (MUST): The contract is the deliverable downstream work depends on. Keep it stable; widen it deliberately,
  not per-guess.
- RULE-06 (MUST): State plainly in your handoff: what was built and verified, what is guessed and pending, and the
  one-file path to finalize each ⚠️.
- Capabilities: read available specs and documents; write project code (contract, core, adapter, mock, tests); no access to real hardware or production is required.

### Failure boundaries
- If the unknown is the entire task ("we do not know what to build"), do not use this skill; clarify with the user.
- If the unknown is cheap to resolve now, look it up instead of quarantining it.
- If a guessed value appears in two places, isolation is broken; mark the task **blocked** until step 7 fixes it.
- If conformance has not passed, keep `verified:false` and fail-safe defaults; report **partial** status clearly in the handoff.

## HOW

### Main workflow
| Step | Type | Inputs | Action | Outputs/exit | Failure/next |
|---|---|---|---|---|---|
| W01 | judgment | spec | Enumerate unknowns; tag ⚠️ + source of truth | unknowns list | can be checked cheaply → not an unknown |
| W02 | judgment | unknowns | Define the stable boundary (contract) | contract without ⚠️ values | contract includes ⚠️ → redo |
| W03 | effect | unknowns | Quarantine: 1 config + 1 adapter, best-guess + `verified: false` | config + adapter | — |
| W04 | effect | contract | Build everything above the boundary — fully | tested core | if it imports a quarantined value, fix it |
| W05 | effect | contract + adapter | Mock/stub against the same contract | offline E2E | — |
| W06 | effect | adapter | Ship the Adapt-kit: `ADAPT-CHECKLIST` + conformance | kit | — |
| W07 | deterministic | codebase | Guard the boundary (lint/review note) | no leaks | leak found → fix before proceeding |

Detailed steps (source of truth for W01–W07):

1. **Enumerate the unknowns.** List every fact you don't have or can't verify. Tag each ⚠️ and
   note its source-of-truth (real hardware, prod data, a doc you lack, a stakeholder decision).
   If a "fact" can be looked up cheaply now — look it up; it's not an unknown.

2. **Define the stable boundary (the contract).** Write the domain-level interface that
   everything else speaks — types / function signatures / message schema that describe *intent*,
   not the unknown encoding. Rule: the contract must NOT contain any ⚠️ value. (e.g. a
   `SemanticCommand`/`Telemetry` model, not byte offsets; a `PaymentRequest`, not the gateway's
   wire format.)

3. **Quarantine the unknowns.** Put EVERY unknown-dependent constant in ONE config file and
   EVERY unknown-dependent logic in ONE adapter module behind the contract. Seed each with a
   best-guess default from whatever doc you have, mark each `// ASSUMPTION (source / not verified)`,
   and add an explicit `verified: false` flag. The adapter is the only thing that knows the unknown.

4. **Build everything above the boundary — fully.** UI, business logic, transport, safety/error
   handling, validation: all written against the contract, complete and tested. They never import
   a quarantined value.

5. **Build a mock/stub that speaks the same contract.** It lets the whole system run end-to-end
   *today* without the real unknown. Make the mock honor the same adapter/config so it doubles as
   the conformance harness later.

6. **Ship the Adapt-kit.** Produce (a) a short `ADAPT-CHECKLIST` — the exact steps to finalize once
   the unknown is known (edit config → edit adapter → run conformance → flip `verified:true`), and
   (b) conformance tests / vectors that must pass before the guessed values are trusted in
   production / against real hardware.

7. **Guard the boundary.** Add a lint rule or review note: quarantined values must not leak past
   the adapter. If a guessed constant appears in two places, the isolation is already broken — fix
   it before moving on.

### Branches
| ID | Kind | Guard | Behavior | Skip / failure | Rejoin |
|---|---|---|---|---|---|
| B01 | recovery | W07 finds the same guessed value in two places | move it into the adapter/config and remove the duplicate | — | W07 |

### Validation and stopping
Deterministic: core + mock E2E tests pass against the contract; conformance tests/vectors are the only gate for setting `verified:true`. Review: the contract has no ⚠️ values and the boundary has no leaks (lint rule or review note). Stop when the handoff fully lists what is built/verified versus guessed/pending.

### Examples
- **Positive:** lite3-controller-ui — the MotionSDK protocol (command codes, byte offsets, endianness, ports) has not been verified on hardware → define the `SemanticCommand`/`Telemetry` contract, quarantine `protocol.config` + `motionsdk-codec`, fully build UI/WS/bridge/safety, create a UDP mock host for offline E2E, and make the Adapt-kit turn protocol finalization into a one-file change.
- **Boundary/failure:** the user says "we do not know what this app does; build it anyway" → the entire task is unknown → do not use this skill; clarify the requirements. If a payment gateway wire format is unknown, the `verified:false` default must reject real transactions (fail-safe), never assume success.

### Reference — Quick template (adapt to the stack)
```
contract/         # stable domain types — NO unknown values        (built now, tested now)
  └ model.*       #   intent-level: commands, telemetry, requests
core/             # UI / logic / transport / safety on the contract (built now, tested now)
adapter/
  ├ config.*      # ⚠️ ALL unknown constants + verified:false       (quarantine)
  └ codec.*       # ⚠️ encode/decode against the unknown            (quarantine, swap 1 file)
mock/             # speaks the same adapter → offline E2E + conformance harness
ADAPT-CHECKLIST.* # 5-step finalize procedure when the unknown is known
conformance.*     # vectors that gate verified:true
```

### Reference — Worked example (where this was distilled from)
lite3-controller-ui: the MotionSDK protocol (command codes, byte offsets, endian, ports) was
unverified vs real hardware. The contract = `SemanticCommand`/`Telemetry`; the quarantine =
`protocol.config` + `motionsdk-codec`; UI/WS/bridge/safety built fully on the contract; a UDP
mock host gave full offline E2E; an Adapt-kit (checklist + conformance vectors) made finalizing
the protocol a one-file edit.

### Delivery
End with a short handover in chat (or in the plan/STATUS location required by the repo): what was built and tested, what remains quarantined (⚠️ + `verified:false`), and the checklist for finalizing it once the unknown is verified.
