---
name: impact-check
description: "Map callers and dependents of a shared function/class/variable before changing it. Trigger when the user asks 'what does this function affect?', 'who calls this?', 'rename/change its signature', 'impact', or 'blast radius', or is about to change code used in multiple places. Read-only; continue with `safe-change` after the impact is known. Vietnamese triggers: 'sửa hàm này có ảnh hưởng gì', 'ai đang gọi', 'đổi tên/đổi chữ ký', 'sắp sửa code dùng ở nhiều chỗ'."
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "1.0.0"
  loop: dev-loop
---

# Skill: impact-check

## WHAT

### Purpose and context
- **Purpose:** Before modifying any symbol (function, class, variable, config key), map all dependents so no callers are blindsided.
- **Trigger (when to use):**
  - Before editing a shared utility, base class, or widely imported module
  - Before renaming or deleting anything
  - As the first step of `safe-change` or `propose`
- **Non-goals:** Do not modify code (output only); do not create a wiki page for an undocumented symbol (only report the gap).

### Mental model
`symbol → every reference (import · call · read output) → Direct / Indirect → test refs separately → report + wiki gap`.

### Input and output contract
| | Field | Required? | Meaning |
|---|---|---|---|
| In | symbol(s) to change | yes | function, class, variable, config key |
| Out | reference list | yes | file path, line number, usage, Direct/Indirect label; explicitly say if there are no external references |
| Out | test references | if present | list separately |
| Out | wiki gap | if present | symbol is undocumented in `wiki/` |

### Rules and capabilities
- RULE-01 (MUST): Do not modify anything during this skill; output only.
- RULE-02 (MUST): For a large codebase, search by symbol name and file pattern (e.g. all `*.ts` files).
- RULE-03 (MUST): Do not assume a symbol is unused because there are no direct callers; check indirect dependents too.
- Capabilities: read/search the whole codebase (text search or code graph). Read only; do not write files.

### Failure boundaries
- Ambiguous symbol (multiple definitions with the same name) → **clarify** the exact symbol.
- No references outside the file → **succeeded**; explicitly say "0 references outside this file".
- Search is incomplete (codebase is too large or search failed) → **partial**; state the searched scope.

## HOW

### Main workflow
| Step | Type | Inputs | Action | Outputs/exit | Failure/next |
|---|---|---|---|---|---|
| W01 | judgment | requested change | Identify the exact symbol(s) | symbol list | ambiguous → clarify |
| W02 | deterministic | symbol | Search the entire codebase for imports/calls/references | hits | large codebase → search by name + file pattern |
| W03 | deterministic | hits | Record file path, line, and usage | reference table | — |
| W04 | judgment | reference table | Classify Direct / Indirect | labeled references | — |
| W05 | deterministic | references | Report all references; separate test refs; state zero results clearly | report | — |
| W06 | deterministic | `wiki/` | Note an undocumented symbol (do not create an entry) | gap note | — |

Detailed steps (source of truth for W01–W06):

1. Identify the exact symbol(s) to change.
2. Search the entire codebase for every import, call, and reference to each symbol.
3. For each reference, record the file path, line number, and how it uses the symbol.
4. Classify each reference:
   - **Direct** — calls or imports the symbol itself
   - **Indirect** — depends on behavior produced by the symbol (e.g. reads its output)
5. Report the complete list. If no references are found outside the file, say so explicitly.
6. List references in test files separately; they must be updated or may give false confidence.
7. If the symbol is not documented in `wiki/`, report that gap; do not create an entry.

### Branches
| ID | Kind | Guard | Behavior | Skip / failure | Rejoin |
|---|---|---|---|---|---|
| B01 | conditional_required | large codebase | search by symbol name and file pattern (RULE-02) | — | W03 |
| B02 | conditional_required | reference in a test file | list separately and warn that it must be updated | none → skip | W06 |

### Validation and stopping
Stop when every hit has a path, line, and Direct/Indirect label. Do not conclude "unused" merely because there are no direct callers (RULE-03). Do not modify code files.

### Examples
- **Positive:** Change the signature of `formatDate(d)` in `src/utils/date.ts` → 12 Direct (imports) + 2 Indirect (read the output string to parse it) + 3 test references listed separately → report in the response.
- **Boundary/failure:** Config key `retry_limit` has no direct callers but is read through dynamic `config[key]` → classify as Indirect; do NOT report it as "unused". If the search is incomplete, report partial results and the searched scope.

## Output language

Use the language the user requests for the report. If no language is requested, follow the conversation language; if there is no language context, use English. Preserve code, file paths, exact identifiers, and required status labels.

## Next steps

Once callers are known, continue with `safe-change`.
