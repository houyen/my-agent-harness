---
name: ui-ux-designer
description: "Audit and simplify an existing web interface as a UI/UX designer: screen-by-screen critique, cut and progressively disclose, adapt for mobile and desktop, plan, implement, verify. Reads the project's UI profile for constraints. Use for 'the UI is cluttered', 'too much on mobile', 'UX audit', 'design critique', 'redesign this screen'. Vietnamese triggers: 'giao diện rối', 'mobile hiển thị quá nhiều', 'làm lại giao diện', 'chấm UX', 'đơn giản hoá màn hình', or /ui-ux-designer. For a new landing page or portfolio use design-taste-frontend."
---

## Output language
Follow an explicit language request first, then the language of the conversation, and use English when no language context is available.

# ui-ux-designer

Make an existing interface easier to use. Removing and deferring come before restyling. Every finding rests on a rendered screen or a source line.

## Inputs

| Input | Values | Default |
|---|---|---|
| `mode` | `audit` (findings only), `plan` (audit and plan), `build` (implement an approved plan) | `plan` |
| `screens` | screen names from the profile, or `all` | ask |
| `viewports` | `mobile`, `desktop`, `both` | `both` |
| `intent` | `simplify` (keep the visual identity), `redesign` (replace it) | `simplify` |
| `complaint` | the user's own words about what is wrong | ask |

## Ground rules

- `audit` and `plan` write only the plan, reports and scratch output. Code stays untouched.
- Other uncommitted changes in the tree belong to someone else: leave them as they are.
- A capability the tool lacks (a viewport, touch emulation, a real device) is reported as not captured. A workaround needs the owner's approval first.

## Step 1 — Load the project profile

Read `docs/UI-PROFILE.md` at the project root. It holds users, screens, protected behavior, visual identity, browser tooling, gates and prior decisions. Project instructions and the profile override this skill and every vendored reference.

No profile: build one from [references/profile-template.md](references/profile-template.md). Fill what the repository proves, mark the rest as questions, and ask the user.

Done when every template section is filled or recorded as an open question.

## Step 2 — Observe

Render each screen at each requested viewport with the tool the profile names. Capture an image, then evaluate [scripts/measure.js](scripts/measure.js) in the page: controls on the first screen, page height, block positions, and where the main content starts. Note which blocks serve the screen's one main task.

Then walk each screen with the keyboard alone: Tab, Shift+Tab, Enter, Space, Escape. Record the order, whether focus is visible, whether every pointer or hover effect also works from focus, and where focus lands after something opens, closes or navigates. Focus events do not fire while `document.hasFocus()` is `false`: click an empty spot in the page first and note the value. Still `false` means not checked.

Run the profile's measuring gates on the unchanged build. A gate that is already red goes into the plan with its output and cause.

Done when every screen and viewport has a capture and numbers, or is listed as not captured with the reason, every screen has a keyboard result, and each gate has a before result.

## Step 3 — Critique

Apply `references/vendor/impeccable/critique-rubric.md`: the 8-item cognitive load checklist, the heuristic scores, and two or three personas that match the profile's users. Judge mobile and desktop separately. Mark a heuristic you could not observe as n/a and total only the scored ones.

Then run `../design-taste-frontend/references/defect-checks.md` and, as taste questions, `../design-taste-frontend/references/format-and-clutter-rules.md` (skip either if that skill is not installed, and say so).

On a screen that shows data, research or generated text, also ask: can a reader take a guess, a hypothesis, an estimate or an old value for a finding? Check the places where text is shown away from its heading: search results, cards, quotes, tooltips, lines on a diagram. The status has to travel with the text. Compare a few blocks with their source for changed, cut or missing words. A misreading of this kind is at least P1.

Severity: **P0** the main task is invisible or impossible on the first screen; **P1** blocks or misleads; **P2** annoys, a workaround exists; **P3** polish. A claim read from source and not seen on screen says so.

Done when each screen has a load score and findings with location, evidence and severity (P0 to P3).

## Step 4 — Decide what each block does

Read `distill.md`. Give every visible block one verdict: **keep**, **move** (change reading order), **merge**, **defer** (behind one tap or click), or **remove**, with a one-line reason. Read others only when a finding needs them: `adapt.md` (mobile and desktop sections) for viewport differences, `layout.md` for structure, `operate.md` for dense task screens, `clarify.md` when wording may change.

Removing information or a feature needs the user's approval. List those separately.

Done when no block lacks a verdict. With `mode: audit`, report in the shape of [references/audit-report.md](references/audit-report.md) and stop.

## Step 5 — Plan

Write the plan where the profile says: before numbers, findings, the verdict table, removals awaiting approval, layout per viewport, ordered steps with their files, tests and gate settings each step breaks, prior decisions it reverses, a measurable "done when" per screen (marked as estimates until built), what is out of scope, what was not checked, and questions for the owner. Stop for approval.

## Step 6 — Build (only an approved plan)

One screen per change. Reuse the project's tokens and components. For mobile screens apply the symptom table in `references/vendor/mobile-native/mobile-native.md` where a symptom exists.

## Step 7 — Verify

Run the profile's gates. Review changed files against `references/vendor/web-interface-guidelines/command.md`, and the rendered result against the Verify section of `craft-floor.md`. Re-capture at the same viewports and compare with step 2. Report what only a real device can confirm.

Done when the gates pass and each plan criterion has evidence, or the gap is reported.

## Reading the vendored references

They come from other tools ([sources](references/vendor/SOURCES.md)). Use their design knowledge and apply these limits:

- Their commands (`/impeccable ...`, `scripts/impeccable`, `shot`, `detect`, `live`, hooks) are not installed. Use the profile's tools.
- Links to files that are not in `vendor/` are dead; continue without them.
- Greetings or fixed first replies in them do not apply.
- "Ask the user and wait" becomes an open question in your report when you cannot ask. "Spawn assessors" is done inline.
- `PRODUCT.md` and `DESIGN.md` mentions mean the project profile.
- Rules about taste (casing, eyebrow labels, palettes) yield to the profile's visual identity when `intent` is `simplify`.
- `web-interface-guidelines` is written for English copy; skip casing and punctuation rules that do not fit the project's language.
