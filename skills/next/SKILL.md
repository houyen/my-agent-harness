---
name: next
description: "Recommend the next skill for the current situation: inspect the conversation, git state, and .scratch/ files; explain why; do not run the suggested skill. Manually invoke with /next. Vietnamese trigger: \"giờ nên dùng skill nào?\""
disable-model-invocation: true
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.


# next

Recommend the next skill for the current situation. Do not run it.

## Process

1. **Inspect the situation before asking.** Use the latest conversation, then quickly check:
   `git status -s`, `git log -3 --oneline`, and whether `.scratch/*/spec.md`, `.scratch/*/issues/`, or `GLOSSARY.md` exist.
2. **Identify the current stage** using the table below. Repository evidence takes precedence over guesses:
   - `spec.md` exists but `issues/` does not → `/to-tickets`
   - uncommitted changes exist and implementation is complete → `/qc-code`, then `/verify-before-commit`
3. **Reply in exactly three lines:** the primary skill (what to type), why it fits now, and at most two alternatives with the conditions for choosing them.
4. If the stage is unclear, ask exactly ONE question, then answer using step 3. Finish once you have named one primary skill.

## Stage table

| Situation | Skill |
|---|---|
| Request is ambiguous; need is unclear | `/grill-me` |
| Need to settle terminology or an architecture decision | `/grill-with-docs` |
| The answer lies with someone else (client, stakeholder) | `/to-questionnaire` |
| Work is too large for one session and still unclear | `/wayfinder` |
| Discussion is complete and needs to become a document | `/to-spec` (synthesize) or `/propose` (write a spec, then stop for approval) |
| A spec exists and work needs to be split | `/to-tickets` |
| Assigning work to an agent without context | `/plan` |
| Working on a ticket | `tdd` |
| About to change shared code | `impact-check`, then `safe-change` |
| There is a bug or incident | `/orca-issue` |
| Meeting minutes or rough notes need to become numbered requirements | `/ba-requirements` |
| Have a task list and need to prioritize it | `/po-prioritize` |
| Have an analysis or metrics report to review before sending | `/validate-data` |
| Client requests a change or addition to the agreed scope | `/ba-change-request` |
| Preparing/running UAT, classifying defects, or accepting work | `/ba-uat` |
| Just finished a meeting and need minutes for attendees | `/ba-meeting-minutes` |
| Need to track risks, assumptions, and dependencies or write a weekly report | `/ba-raid-log` |
| Need to understand or design a business process | `/ba-process-map` |
| Need an architecture or state diagram drawn from source code | `/archify-local` |
| Client sent an RFP or brief and needs an estimate and proposal | `/ba-estimate-proposal` |
| Preparing a release and need release notes | `/ba-release-notes` |
| Starting a project and need to decide agile vs. waterfall, contract, and acceptance approach | `/ba-project-setup` |
| Need test cases derived from requirements (many parameters) | `/ba-test-design` |
| Implementation is complete | `/qc-code`, then `/verify-before-commit` |
| Need to check whether design docs or READMEs still match code | `/doc-drift` |
| Do not understand the previous message | `/wait-what` |
| Want to understand something in depth | `/teach-me` |
| Need in-depth research with citations | `research` |
| Need to read Reddit, X, or YouTube | `/agent-reach` (sends queries externally) |
| Session is ending soon | `/orca-handover` |

This table reflects the state on 2026-12-23. Update it whenever a new skill is added to the harness.
