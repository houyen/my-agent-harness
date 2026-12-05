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

## Step 1 — Load the project profile

Read `docs/UI-PROFILE.md` at the project root. It holds users, screens, protected behavior, visual identity, browser tooling, gates and prior decisions. Project instructions and the profile override this skill and every vendored reference.

No profile: build one from [references/profile-template.md](references/profile-template.md). Fill what the repository proves, mark the rest as questions, and ask the user.

Done when every template section is filled or recorded as an open question.

## Step 2 — Observe

Render each screen at each requested viewport with the tool the profile names. Record what is visible before any scroll, the number of choices at each decision point, and which blocks serve the screen's one main task.

Done when every screen and viewport has a capture, or is listed as not captured with the reason.

## Step 3 — Critique

Apply `references/vendor/impeccable/critique-rubric.md`: the 8-item cognitive load checklist, the heuristic scores, and two or three personas that match the profile's users. Read `operate.md` for task screens. Judge mobile and desktop separately.

Done when each screen has a load score and findings with location, evidence and severity (P0 to P3).

## Step 4 — Decide what each block does

Read `distill.md`. Give every visible block one verdict: **keep**, **merge**, **defer** (behind one tap or click), or **remove**, with a one-line reason. Read `adapt.md` for what changes between viewports, `layout.md` for structure, `clarify.md` for labels and messages.

Removing information or a feature needs the user's approval. List those separately.

Done when no block lacks a verdict.

## Step 5 — Plan

Write the plan where the profile says: screen order by user impact, the verdict table, layout per viewport, a measurable "done when" per screen, and what is out of scope. Stop for approval. `mode: audit` ends after step 4.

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
- `PRODUCT.md` and `DESIGN.md` mentions mean the project profile.
- Rules about taste (casing, eyebrow labels, palettes) yield to the profile's visual identity when `intent` is `simplify`.
- `web-interface-guidelines` is written for English copy; skip casing and punctuation rules that do not fit the project's language.
