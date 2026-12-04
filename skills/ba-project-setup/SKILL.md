---
name: ba-project-setup
description: "Record a project's delivery model (waterfall, agile, or hybrid), contract type, acceptance approach, and change control in .ba/project.md; check for conflicting choices so ba-* skills and po-prioritize can adapt. Manual invocation: /ba-project-setup"
disable-model-invocation: true
metadata:
  origin: "Self-authored (2026-11-29), checked against the Scrum Guide 2020 and Agile Manifesto (primary pages). scripts/project_profile.py is original and uses only the standard library. Contract options were gathered from secondary practice sources; see docs/skill-sources-verification.md."
---

# ba-project-setup

The `ba-*` skills default to a **plan-first** approach (approved requirements, change forms, one final UAT round). Agile or hybrid projects may need a different approach. This skill records **the model your project follows** so other skills can adapt.

**This skill does not choose a model for you.** The contract and customer agreement determine it. Treat declarations here as **working assumptions** and compare them with the actual contract; contract terms always prevail.

## Workflow

1. **Find `.ba/project.md`** in the project directory. If it exists, read it, ask the user what has changed, and continue at step 4. If absent, ask the questions in step 2.
2. **Ask each question in turn; do not guess** (use the `grilling` interview approach; if unknown to the user, record `unknown` or leave blank):

   | Key | Question | Options |
   |---|---|---|
   | `project` | Project name | free text |
   | `delivery_model` | Primary delivery model | `waterfall` (sequential phases), `agile` (short iterations, frequent delivery), `hybrid` |
   | `contract` | Contract type | `fixed_price`, `fixed_price_per_sprint`, `fixed_price_per_story_point`, `fixed_must_tm_rest` (fixed price for agreed Must scope, T&M for the rest), `time_and_materials`, `target_price`, `outcome_based`, `unknown` |
   | `acceptance` | When does the customer accept work? **May have multiple tiers, separated by commas** (a hybrid project may accept each sprint and contract milestone) | `end_of_project`, `per_milestone`, `per_sprint`, `per_release` |
   | `change_control` | How are requirement changes handled? | `formal_cr` (form and approval), `backlog_reorder` (PO reorders backlog), `hybrid` (backlog within budget, form beyond it) |
   | `product_owner` | Who is the PO? | `client`, `vendor_proxy`, `shared` |
   | `requirements_style` | Requirements format | `srs` (full document), `user_stories`, `both` |
   | `sprint_length_days` | Sprint length, if applicable | number of days |
   | `definition_of_done` | When is an item considered done? | short text or path |

3. **Write `.ba/project.md`**, one `key: value` per line; lines beginning with `#` are comments. Note the source for each declaration when available (for example, "contract clause 4" or "customer said verbally").
4. **Validate:** `python3 -I ~/.claude/skills/ba-project-setup/scripts/project_profile.py .ba/project.md --format md --lang en`
   The CLI defaults to its legacy Vietnamese output; pass `--lang en` for English. The script reports format errors (unknown keys or values, duplicate keys) and conflicts, for example agile with only end-of-project acceptance, waterfall with sprint acceptance, fixed price with backlog-only change control, sprints longer than a month, missing Definition of Done, or a vendor-side PO. For each warning, ask the user whether it is intentional or mistaken and record their answer in a comment.
5. **Show the user the adjustments** for each skill (for example, `--skill ba-uat`) and ask them to confirm the output matches their working practice.

Complete when the file has no errors, every remaining warning has a reason recorded, and the user has confirmed the adjustments.

## Source notes (for user questions)

- **Scrum Guide 2020:** The Product Owner is one person, accountable for value and backlog management; work can be delegated, accountability cannot. A Sprint is fixed and at most one month. Do not make changes that endanger the Sprint Goal; scope can be clarified and renegotiated with the PO. Work is part of an Increment only when it meets the Definition of Done. Sprint Review is not a gate for releasing value. Anyone who wants to change the backlog must persuade the PO.
- **Agile Manifesto (principles):** welcome changing requirements, even late; deliver working software frequently, from weeks to months, preferring shorter timescales; business people and developers work together daily.
- **Waterfall:** the term does not appear in Royce's often-cited 1970 paper; Royce called a model that tests only at the end "risky" and proposed extra risk-reduction steps (secondary source: Wikipedia; the original paper has not been read).
- **Contracts for agile projects:** consultant and consulting-firm articles (secondary sources, practice perspectives rather than research) suggest fixed-scope fixed-price is hard to combine with change, T&M suits agile better but can reduce cost control, and hybrid models (sprint pricing, target price, outcome based) are common compromises. There is no single standard definition of "hybrid."

## Hybrid projects

"Hybrid" has no standard definition. A common outsourced form fixes a contract baseline and Must scope, delivers in sprints, accepts in two tiers (each sprint and contract milestones), and handles changes through backlog ordering within budget or a CR beyond it. When setting `delivery_model: hybrid`, **comment in the file on which scope is fixed by contract and which is flexible** (for example, "Must: FR-1, FR-2, FR-4; T&M: FR-3, FR-5 and new items"). Other skills need this boundary to classify changes.

## Rules

- **Do not guess** contract type, acceptance approach, or PO identity. If unknown, record `unknown` and remind the user to ask the customer.
- **Do not use declarations to overrule the contract.** If they conflict, the contract wins.
- Warnings do not have to be "fixed": they are practice conventions. If the team has a reason, record it and keep the declaration.
- The script reads the file and prints results only. No network access or file writes.

## `.ba/project.md` example

```text
# Delivery model (working assumption; check against contract)
project: Appointment reminders
delivery_model: hybrid          # contract clause 3: sprint delivery, fixed baseline scope
contract: fixed_must_tm_rest   # fixed price for Must, capped T&M for remaining scope
# Contract Must: FR-1, FR-2, FR-4. T&M: FR-3, FR-5 and new items (cap: <amount>)
acceptance: per_sprint, per_milestone   # two acceptance tiers
change_control: hybrid          # within budget: reorder backlog; beyond it: CR
product_owner: client
requirements_style: both
sprint_length_days: 14
definition_of_done: "Review complete, automated tests pass, demo works in staging"
```

## Output language

Use the requested language for human-facing output. If the user does not specify a language, follow the conversation, including when the user only enters the slash command. Use English when there is no language context. Preserve required IDs, machine-readable fields, and verbatim source quotations.

## Next steps

With a profile, `ba-requirements`, `ba-change-request`, `ba-uat`, `ba-estimate-proposal`, `po-prioritize`, and `ba-release-notes` read it. If contract terms are unclear, use `/to-questionnaire` to ask the customer or business owner.
