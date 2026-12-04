---
name: safe-change
description: "Safely change shared code without breaking its callers: identify callers, make a minimal edit, and rerun affected tests. Trigger when the user says 'safe change', 'avoid breaking other callers', 'refactor a shared function', or 'change an internal API'. Run `impact-check` first if callers are unknown. Vietnamese triggers: 'sửa an toàn', 'đừng làm vỡ chỗ khác', 'refactor hàm chung', 'đổi API nội bộ'."
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "1.0.0"
  loop: dev-loop
---

# Skill: safe-change

## WHAT

### Purpose and context
- **Purpose:** Change shared code (a function/class/module with multiple callers) without breaking existing callers.
- **Trigger (when to use):** Modifying any function, class, or module called from more than one place.
- **Non-goals:** Do not opportunistically refactor adjacent code, add tests outside the task scope, or search for callers manually instead of using `impact-check`.

### Mental model
`shared symbol → impact-check (callers + dependents) → current observable behavior → minimal change → each caller: backward-compatible or explicitly updated → tests (if any) → "Changed X. Verified Y" → repository gate`.

### Input and output contract
| | Field | Required? | Meaning |
|---|---|---|---|
| In | symbol/module to change + requested change | yes | an item with more than one caller |
| In | module tests | no | run them if present; if absent, state that in the commit message |
| Out | minimal change + verified/updated callers | yes | consider every caller found in step 1 |
| Out | confirmation "Changed X. Verified Y still works." | yes | then run the repository gate |

### Rules and capabilities
- RULE-01 (MUST): If backward compatibility is impossible, surface this to the user before proceeding.
- RULE-02 (MUST): Change only what the task requires; do not refactor opportunistically.
- RULE-03 (MUST): If no tests exist, it is acceptable to say so; do not add tests outside task scope.
- Capabilities: query caller/dependent graph; read and edit code within task scope; run local tests. Do not write files outside task scope.

### Failure boundaries
- Backward compatibility cannot be preserved → **clarify**: stop and tell the user before proceeding (RULE-01).
- Tests fail after the change → **blocked**, do not proceed to commit.
- No tests exist → **partial** is acceptable: state that in the commit message; do not create tests.

## HOW

### Main workflow
| Step | Type | Inputs | Action | Outputs/exit | Failure/next |
|---|---|---|---|---|---|
| W01 | deterministic | symbol | Run the `impact-check` skill | callers + dependents list | — |
| W02 | judgment | current code | Record current observable behavior (return values, side effects) | behavior baseline | — |
| W03 | effect | request | Make the minimal change; avoid adjacent code | diff | compatibility impossible → B01 |
| W04 | judgment | callers from W01 | For each caller, verify backward compatibility or explicitly update it | every caller considered | — |
| W05 | deterministic | test directory | Find tests and run them if present | rc 0 or note "no tests" | test failure → blocked; no tests → B02 |
| W06 | effect | results | Confirm and run the repository gate (command in CLAUDE.md/AGENTS.md, e.g. `pnpm verify`) | confirmation + gate result | — |

Detailed steps (source of truth for W01–W06):

1. Run the `impact-check` skill to get all callers and dependents.
2. Record current observable behavior (return values, side effects).
3. Make a minimal change. Do not touch adjacent code.
4. For each caller from step 1, verify backward compatibility or explicitly update the caller.
5. `CHECK: ls <test-dir>/*<module>* 2>/dev/null | head -3` — if tests exist, `RUN: <test-cmd>`. If none, explicitly note that in the commit message.
6. Confirm: "Changed X. Verified Y still works." Then run the repository gate (the command named in CLAUDE.md/AGENTS.md, e.g. `pnpm verify`).

### Branches
| ID | Kind | Guard | Behavior | Skip / failure | Rejoin |
|---|---|---|---|---|---|
| B01 | recovery | backward compatibility cannot be preserved | stop and tell the user before proceeding | user does not approve → cancelled | W04 after user approval |
| B02 | conditional_required | no tests exist for the module | state "no tests" in the commit message; do not add tests | — | W06 |

### Validation and stopping
Proceed only after every caller in the `impact-check` list has been considered and tests (if present) pass. Stop after the confirmation and the repository gate; do not do extra refactoring.

### Examples
- **Positive:** Add an optional `timeout=30` parameter to `fetch_page()` with four callers → `impact-check` lists all four; none passes the new parameter, so they remain compatible → module tests pass → "Changed fetch_page signature. Verified 4 callers still work." → repository gate passes.
- **Boundary/failure:** Change `get_user()` from returning a dict to an object while two callers use `user["id"]` → compatibility cannot be preserved → stop and tell the user (B01); do not update callers without approval.

## Output language

Use the language the user requests for explanations. If no language is requested, follow the conversation language; when there is no language context, use English. Preserve exact code, identifiers, status labels, and quoted confirmation text required by this workflow.

## Next steps

After the change, use `/verify-before-commit`.
