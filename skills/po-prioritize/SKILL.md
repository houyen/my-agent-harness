---
name: po-prioritize
description: "Prioritize a backlog using RICE or WSJF scoring, fit items to capacity, then assign MoSCoW with the user. Use user-provided or real data; never invent values. Manual invocation: /po-prioritize"
disable-model-invocation: true
metadata:
  origin: "Self-authored (2026-11-28), checked against sources on 2026-11-29 (see docs/skill-sources-verification.md): RICE from Intercom, MoSCoW from DSDM (Agile Business Consortium), and WSJF from SAFe. No third-party skill was copied. scripts/score.py is original and uses only the standard library."
---

# po-prioritize

Help the Product Owner order work using numbers, then challenge the numbers with judgment. Scores support decisions; they do not replace them.

## Workflow

1. **Get candidate items** from `requirements.md` (`FR-n`), `/to-tickets`, or a backlog supplied by the user. Give each item an ID and short name.
2. **Choose one method; do not mix them:**
   - **RICE** when the number of people affected can be measured (consumer-facing products): `reach × impact × confidence ÷ effort`.
   - **WSJF** for mixed value (business value, urgency, risk reduction), often for internal work and infrastructure: `(business value + time criticality + risk reduction) ÷ job size`.
3. **Get values from the user or real data. Do not fill them in yourself.** Record the source for each number (measurement or whose estimate it is). Ask for missing values; items without them stay pending and do not enter the table.
   - RICE (Intercom): `reach` is people or events per period; **use measured values when available**, never guess. `impact` uses a 3-scale: 3 (massive), 2 (high), 1 (medium), 0.5 (low), 0.25 (minimal). `confidence`: 1 (high), 0.8 (medium), 0.5 (low); below 0.5 is a "bet." Use **one unit for all effort values** (Intercom uses person-months).
   - WSJF (SAFe): cost of delay combines relative user/business value, time criticality, and risk reduction and/or opportunity enablement (the `risk_reduction` field combines the latter). Divide by relative `job_size`. A Fibonacci-like scale (1, 2, 3, 5, 8, 13, 20) is common; this scale has not been verified against SAFe's primary source because it requires login.
4. **Write `.scratch/<slug>/priority-input.json`** and run:
   `python3 -I ~/.claude/skills/po-prioritize/scripts/score.py .scratch/<slug>/priority-input.json --format md --capacity <N>`
   `--capacity` is total team effort available in the period; omit it if unknown.
5. **Challenge the result** before presenting it:
   - Treat scores less than 10% apart as a tie; decide using dependencies, risks, or strategy.
   - If a low-confidence item ranks near the top, suggest a discovery or experiment before committing.
   - If a low-ranked item is a technical dependency for a higher-ranked item, move it up and explain why.
6. **Assign MoSCoW with the user**, using DSDM definitions:
   - **Must:** ask "what happens if this is missing?" If the project loses its purpose, it is Must. If a workaround exists, even a difficult manual one, it is not Must.
   - **Should:** important but has a workaround; distinguish it from Could by the degree of pain when missing (value or number of people affected).
   - **Could:** desirable; acts as a buffer and is the first scope to drop if time runs short.
   - **Won't (this time):** explicitly agreed not to deliver in this time frame; record the reason so it is not silently reintroduced.

   Add a `moscow` field to every item. The script reports effort percentages and warns when Must exceeds 60% or Could is below 20% (DSDM reference levels; Won't is excluded). The user and customer PO decide the labels.
7. **Write `.scratch/<slug>/priorities.md`** with the ranked table, capacity line, data sources and confidence, challenges from step 5, MoSCoW table, and decisions awaiting the user.

Complete when every ranked item has sourced values, the user has confirmed MoSCoW, and each excluded item has a reason.

## Rules

- **Do not invent values.** Attribute estimates and identify them as estimates.
- **Do not compare RICE with WSJF** or compare scores across periods that use different scales.
- **Do not alter values to get a desired rank.** If another reason should change the order, state it in step 5.
- The script reads JSON and prints results only. No network access or file writes.

## Input format

```json
{
  "method": "rice",
  "items": [
    {"id": "FR-1", "name": "Customer self-service refunds", "reach": 800, "impact": 2, "confidence": 0.8, "effort": 4}
  ]
}
```

For WSJF, use `business_value`, `time_criticality`, `risk_reduction`, and `job_size` instead of the four RICE fields. An item may also include `"moscow": "must|should|could|wont"`.

## Adapt to the project's delivery model

The default assumes a **continuously ordered backlog (suited to agile; in waterfall, use it to set phase or release scope)**. If `.ba/project.md` exists in the project directory, run `python3 -I ~/.claude/skills/ba-project-setup/scripts/project_profile.py .ba/project.md --skill po-prioritize --lang en` and follow its adjustments; those override conflicting steps above. If the file is absent, tell the user this default is in use and suggest `/ba-project-setup`. Actual contract terms always prevail.

## Output language

Use the requested language for human-facing output. If the user does not specify a language, follow the conversation, including when the user only enters the slash command. Use English when there is no language context. Preserve required IDs, machine-readable fields, and verbatim source quotations.

## Next steps

With an approved `priorities.md`, use `/to-tickets` for Must and Should items. For oversized or unclear work, use `/wayfinder`. For items requiring confirmation from someone else, use `/to-questionnaire`.
