---
name: ba-uat
description: "Prepare and coordinate UAT for an outsourced project: generate scenarios from acceptance criteria (AC) in requirements.md, set entry and exit criteria, record results, classify defects, and prepare an acceptance record. Manual invocation: /ba-uat"
disable-model-invocation: true
metadata:
  origin: "Self-authored (2026-11-29) from common UAT practice. scripts/uat_from_ac.py is original and uses only the standard library. A search of skills.sh and GitHub found no sufficiently reliable UAT skill to reuse or draw from."
---

# ba-uat

UAT is the customer's confirmation that the product meets business needs (formal testing against user needs, requirements, and business processes to decide whether acceptance criteria are met; based on an ISTQB definition read in a secondary source). **Testers are the customer's business users, not developers.** The BA prepares, guides, and classifies results; the BA does not mark them "pass."

## Workflow

1. **Set the comparison baseline.** Obtain `requirements.md` approved by the customer (version and approval date). If none exists, stop and ask.
2. **Generate scenario skeletons** from ACs:
   `python3 -I ~/.claude/skills/ba-uat/scripts/uat_from_ac.py requirements.md --format md`
   Use `--format csv` for a spreadsheet. Each `GIVEN … WHEN … THEN …` AC becomes a scenario. The script separately reports FRs without ACs, ACs missing one of the three parts, placeholder text, and open questions. **Resolve these with the customer before UAT**; do not skip them.
3. **Make scenarios usable by business testers.** For each, specify tester role, concrete test data, steps using the actual screens, and an observable expected result. Add negative and boundary scenarios (from `/ba-test-design` if available). Do not invent data or expected results; ask if requirements do not say.
4. **UAT entry criteria** (all must be met):
   - system testing is complete, with no Critical or High defects open;
   - UAT environment and data are ready, and role-based accounts are provisioned;
   - customer has reviewed and approved the scenario set;
   - testers have been shown how to record results and report defects.
5. **Run UAT.** Record each scenario as Pass, Fail, Blocked, or Not run. For failures, record a defect ID and evidence (screenshots, data used). Do not change scenarios mid-run; if a change is needed, record the new version and reason.
6. **Classify each defect** against the approved AC:

   | Comparison | Type | Next action |
   |---|---|---|
   | AC says X; system behaves differently | **Defect** | Fix and rerun the scenario |
   | AC is ambiguous; parties interpret it differently | **Clarification needed** | Agree in writing and update requirements |
   | AC does not cover this behavior | **Scope change** | Refer to `/ba-change-request` |
   | Test data or environment caused the failure | **Environment/data** | Correct setup and rerun |
   | Duplicate of an existing defect | **Duplicate** | Merge |

   A "defect" here means the product fails to meet a requirement or specification (ISTQB). Severity: **Critical** (blocks core business or loses/corrupts data), **High** (major function is wrong but has a workaround), **Medium** (minor function is wrong), **Low** (interface or wording). These four levels are **working conventions, not traced to a standard** (original severity and priority definitions were not found); the project should have customer-approved definitions. Fix deadlines per severity come from the contract; ask rather than guess.
7. **UAT exit criteria:** all high-priority scenarios pass; no Critical or High defects remain open; every remaining open defect is listed and accepted by the customer in writing, including its ID and planned fix date.
8. **Prepare the acceptance record** from the template below for customer signature.

Complete when every scenario has a result, each defect has a type and severity, and the record lists open defects accepted by the customer.

## Rules

- **Do not reclassify a defect as a scope change to avoid responsibility**, or a scope change as a defect to avoid payment. Classify from the cited AC and its ID.
- **Do not mark a scenario as passing on the tester's behalf.** The customer's business tester records the result.
- Mask names, phone numbers, email addresses, and real accounts in reports; use roles or IDs.
- Screenshots and defect data may contain customer information; review them before sharing externally.
- The script reads `requirements.md` and prints results only. No network access or file writes.

## UAT acceptance record template

```markdown
# UAT acceptance record: <project> · version <x>
Compared requirements baseline: <version, approval date> · Environment: <name, build version> · Period: <dates>

## Results
| Priority | Total | Pass | Fail | Blocked | Not run |

## Defects
| ID | Scenario | Type | Severity | Status | Notes |

## Open defects accepted by the customer
| ID | Description | Planned fix date | Approver |

## Conclusion
Pass | Conditional pass (state conditions) | Fail

## Sign-off
| Role | Name (or ID) | Date |
```

## Adapt to the project's delivery model

The default assumes **one acceptance round at the end of the project**. If `.ba/project.md` exists in the project directory, run `python3 -I ~/.claude/skills/ba-project-setup/scripts/project_profile.py .ba/project.md --lang en --skill ba-uat` and follow its adjustments; those override conflicting steps above. If the file is absent, tell the user this default is in use and suggest `/ba-project-setup`. Actual contract terms always prevail.

## Output language

Use the requested language for human-facing output. If the user does not specify a language, follow the conversation, including when the user only enters the slash command. Use English when there is no language context. Preserve required IDs, machine-readable fields, and verbatim source quotations.

## Next steps

For a defect classified as a scope change, use `/ba-change-request`. For AC clarification with the customer, use `/to-questionnaire`. After UAT passes, use `/orca-handover` or prepare handover and user guidance.
