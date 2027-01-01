---
name: ui-ux-designer
description: "Audit and simplify an existing web interface: measure each screen, decide what to keep, merge, defer or remove, plan in stages, implement after approval. Reads the project's UI profile. Use for 'the UI is cluttered', 'too much on mobile', 'UX audit'. Vietnamese triggers: 'giao diện rối', 'chấm UX', 'đơn giản hoá màn hình', or /ui-ux-designer. For a new page use design-taste-frontend."
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.

# ui-ux-designer

Make an existing interface easier to use. Removing and deferring come before restyling. Every finding rests on a rendered screen or a source line.

## Inputs

| Input | Values | Default |
|---|---|---|
| `mode` | `audit` (findings and verdicts), `plan` (audit and plan), `build` (implement an approved plan) | `plan` |
| `screens` | screen names from the profile, or `all` | the screens the user names; otherwise ask |
| `viewports` | `mobile`, `desktop`, `both` | `both` |
| `intent` | `simplify` (keep the visual identity), `redesign` (replace it) | `simplify` |

`audit` and `plan` leave the code untouched. A capability the browser tool lacks is reported as not captured; a workaround needs the owner's approval.

## Step 1: Load the profile

Read `docs/UI-PROFILE.md` at the project root: users, screens, protected behavior, visual identity, browser tooling, gates, prior decisions. Project instructions and the profile override this skill and its references.

No profile: for `audit` and `plan`, continue and list your assumptions about users and main task. Before `build`, draft one from [references/profile-template.md](references/profile-template.md), fill what the repository proves, and ask the user about the rest.

## Step 2: Observe

For each screen and viewport, capture an image and evaluate [scripts/measure.js](scripts/measure.js) in the page. Then:

- Complete the screen's main task once, on test data only. Check that counts, lists and messages agree with the new state.
- Repeat it with the keyboard alone. Record whether every control is reachable, focus is visible, and where focus lands after something opens or closes. Focus events need `document.hasFocus()` to be `true`: click an empty spot first; still `false` means not checked.
- Read the source for what the screen does on failure, on a slow response and on a second click.

Before `build`, also run the profile's gates on the unchanged code and record the result.

Done when every screen and viewport has a capture, numbers, a main-task result and a keyboard result, or is listed as not captured with the reason.

## Step 3: Rank the findings

| Severity | Meaning |
|---|---|
| P0 | The user loses data, triggers something irreversible by mistake, or cannot complete the main task |
| P1 | The screen misleads, or the main task is hidden or slow |
| P2 | Annoying, with a workaround |
| P3 | Polish and taste |

List P0 first, data loss at the top. Each finding gives location, problem, evidence and fix; a claim read only from source says so. Judge mobile and desktop separately.

A failed load shown as zero, or an estimate, guess or old value shown as fact, is at least P1. The status has to sit next to the value, including in cards, search results and tooltips.

Report findings in plain words. Leave out scores, heuristic names and persona write-ups: they lengthen the report without changing the plan.

## Step 4: Decide what each block does

Give every visible block one verdict with a one-line reason: **keep**, **move**, **merge**, **defer** (behind one tap or click) or **remove**. Group small blocks that share a verdict.

List removals of information or features separately: they need the user's approval.

With `mode: audit`, report coverage, findings, verdicts and what was not checked, then stop.

## Step 5: Plan

Write the plan where the profile says, or in the reply. In this order:

1. Main problem in one or two sentences, then the findings.
2. Verdict table, and the layout per viewport as a short sketch.
3. **Stages.** Stage 1 fixes every P0 and can ship alone. Each stage names its files, the work that needs a backend change, the tests or gates it affects, and a "done when" that someone can check on the screen, such as "at 390 px the first late order and its button fit without scrolling".
4. Removals and questions for the owner, each with a recommended answer. Include any prior decision the plan reverses.
5. Assumptions and what was not checked.

Stop for approval.

## Step 6: Build (approved plan only)

One stage at a time, reusing the project's tokens and components. Leave other uncommitted changes alone. Open a reference only when the stage needs it:

| Need | Reference |
|---|---|
| Different layout on mobile and desktop | `references/vendor/impeccable/adapt.md` |
| New structure or reading order | `references/vendor/impeccable/layout.md` |
| Dense task screen | `references/vendor/impeccable/operate.md` |
| Rewriting labels, errors or help text | `references/vendor/impeccable/clarify.md` |
| A touch or mobile browser symptom | the symptom table in `references/vendor/mobile-native/mobile-native.md` |

These come from other tools ([sources](references/vendor/SOURCES.md)). Use the design knowledge only: their commands, hooks, fixed greetings and links to missing files do not apply, `PRODUCT.md` and `DESIGN.md` mean the project profile, and taste rules yield to the existing identity when `intent` is `simplify`.

## Step 7: Verify

- Run the profile's gates.
- Repeat step 2 at the same viewports and compare the numbers.
- Run `../design-taste-frontend/references/defect-checks.md` on the changed screens; say so if that skill is not installed.
- Review changed files against `references/vendor/web-interface-guidelines/command.md`, skipping its English casing and punctuation rules for other languages.

Done when the gates pass and every "done when" has evidence, or the gap is reported along with what only a real device can confirm.
