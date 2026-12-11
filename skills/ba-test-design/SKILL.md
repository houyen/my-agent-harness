---
name: ba-test-design
description: "Design a minimal pairwise/t-way combination test suite from requirements or a specification: identify parameters, values, and constraints, generate a test table, attach expected results, and trace tests to requirements. Manual invocation: /ba-test-design"
disable-model-invocation: true
metadata:
  origin: "Process inspired by ideas in omkamal/pypict-claude-skill (MIT, 2026-11-28), rewritten in original wording; no code or text copied and no pypict package used. 2026-12-11: oracle and test-purpose guidance based on ideas in alperenkeles.com/posts/vocab-for-testing, rewritten in original wording. scripts/pairwise.py is original and uses only the standard library."
---

# ba-test-design

Turn requirements into a small test set that still covers every pair of values (or every triple with `--strength 3`). Use when a feature has many independent parameters and exhaustive testing would be too large.

## Workflow

1. **Extract parameters from requirements.** Read the specification, ticket, or code. If `/ba-requirements` produced `requirements.md`, derive parameters from `FR-n` items and use those IDs as traceability columns. Treat each input, configuration option, or environmental condition that affects behavior as a parameter. If a value or threshold is unspecified, **do not guess**: list it as unresolved and ask the user (use `grilling`, or `/to-questionnaire` if someone else must answer).
2. **Choose values** using equivalence partitioning and boundary values. Use one representative per equivalence class; add boundary values for numeric parameters.
3. **Declare constraints.** Each business rule that forbids a combination is an item in `forbidden`. Record its reason alongside it.
4. **Write the model** to `.scratch/<feature-slug>/pairwise-model.json` (format below).
5. **Generate the test table:**
   `python3 -I ~/.claude/skills/ba-test-design/scripts/pairwise.py .scratch/<feature-slug>/pairwise-model.json --format md`
   Add `--strength 3` for high-risk areas. Output includes test count, required pair count, and pairs that constraints make impossible to cover.
6. **Attach an expected result to every row**, based on requirements. This is the row's oracle. When requirements fix no exact value but do state something that must always hold (a total is conserved, a retry creates no duplicate), record that property as the expected result. If they state neither, write "Unclear" and ask.
7. **Add negative and boundary cases outside the model:** invalid format, empty input, oversized input, and incorrect access rights. Parameter combinations do not cover these cases.
   Then check which other claims the requirements make: performance (limit and load), security (attack the feature must resist), fault tolerance (network drop or delay, full or failing disk, process killed midway). Add a case for each claim, with its measurable oracle. A claim without a threshold goes to the unresolved list; one the requirements never mention is a question for the user, not an invented test.
8. **Write `.scratch/<feature-slug>/test-cases.md`** with columns for test ID, parameter values, expected result, and related requirement ID (if any).

Complete when every row has an expected result or is listed as unresolved, and every requirement has at least one test row.

## Rules

- **Do not invent values, thresholds, or expected results.** Ask when missing.
- **Why pairwise testing:** NIST (Kuhn, Kacker, Lei) report data indicating that most faults arise from interactions among **three or fewer parameters**, and studies with medical devices showed one to four parameters with a rapid drop thereafter; they also note pairwise testing may be insufficient for safety-critical code. Specific figures (such as rates by interaction strength) were only available here from secondary sources; the original paper has not been read.
- **State the limitation:** pairwise guarantees coverage of every pair. A fault requiring three or more parameters together may be missed. Use `--strength 3` for high-risk areas.
- **Do not paste models or real data into online tools.** Run the script locally.
- The script reads the model and prints results only. No network access or file writes.

## Model format

```json
{
  "parameters": {
    "Login details": ["valid", "invalid"],
    "2FA": ["on", "off"],
    "Remember device": ["yes", "no"],
    "Previous failed attempts": [0, 1, 3]
  },
  "forbidden": [
    {"Login details": "invalid", "Remember device": "yes"}
  ]
}
```

`forbidden` lists partial combinations that must not occur together. Each value must exist in `parameters`.

## Output language

Use the requested language for human-facing output. If the user does not specify a language, follow the conversation, including when the user only enters the slash command. Use English when there is no language context. Preserve required IDs, machine-readable fields, and verbatim source quotations.

## Next steps

With a test table, write tests using `tdd`. If requirements conflict or are incomplete, use `/grill-me`. To send questions to the customer, use `/to-questionnaire`.
