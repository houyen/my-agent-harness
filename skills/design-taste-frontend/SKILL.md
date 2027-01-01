---
name: design-taste-frontend
description: "Build a new page or screen with planned content, defect checks and a review of the rendered captures. Sets no visual style of its own: the brief, the design system and the user's saved examples do. Trigger phrases include 'thiết kế đẹp', 'landing page', 'portfolio', 'đừng làm kiểu template AI', 'design taste', or /design-taste-frontend. To audit or simplify an existing interface use `ui-ux-designer`; to restyle one use `redesign-existing-projects`."
---

# design-taste-frontend — plan, build, check

This skill does not tell you how a page should look. In a blind comparison on three briefs, a version full of style rules lost every time to pages built without it. Design with your own judgment and use this skill for what judgment skips: content order, defects and looking at the result.

## Which skill

| Job | Skill |
|---|---|
| Build a new page or screen | this one |
| Audit an existing interface without touching code, or decide what to keep, merge or remove | `ui-ux-designer` (`mode: audit` or `plan`) |
| Restyle an existing interface while keeping its behavior | `redesign-existing-projects` |

Asked to review or audit: read `../ui-ux-designer/SKILL.md` and follow it with `mode: audit`. Read the file directly, because the skill may be set to manual.

## Precedence

The user's request, the project's `docs/UI-PROFILE.md`, its design system and its recorded decisions come first, then approved entries in `TASTE.md`, then this skill.

## Workflow

1. **Look at what the user likes.** If `~/.claude/taste/TASTE.md` exists, read it and open the captures listed there for this kind of page. They show the level of finish and calm the user picked. Do not copy their subject, colors or layout. Entries marked as pending are not rules.
2. **Read the brief.** Name the subject, the audience and the primary action. If a missing fact would change the page, ask at most three questions in one message.
3. **Plan the content.** List the questions this visitor asks, in order, and give each section one of them. Each section answers with its own evidence: a process shown step by step, a schedule, a diagram, a comparison, a working control. Drop a section that only repeats an earlier one. Use real copy; never invent metrics, testimonials or facts. Done when the headings alone tell the story.
4. **Build it** with real content.
5. **Check for defects** with [references/defect-checks.md](references/defect-checks.md) and the checklist below.
6. **Review the captures** with [references/capture-review.md](references/capture-review.md) and fix what holds up, once. A component or a small edit skips the separate reviewer; look at the captures yourself.

When the user corrects the look, now or later, use `learn-taste`.

## Pre-delivery checklist

Mark each item pass, fail or not checked. An item you could not observe is not checked, never pass.

- [ ] Squint or blur the page: the reading order should remain clear.
- [ ] Text contrast is at least 4.5:1 (large text 3:1) in every theme the product ships.
- [ ] Keyboard users can reach every button and link, and can see focus.
- [ ] At 360 px there is no horizontal scrolling; images have `width`/`height` or `aspect-ratio`.
- [ ] Each screen has exactly one prominent primary action. On a phone, a short form shows it on the first screen.
- [ ] Every route uses the same header layout at a given width.
- [ ] Loading, empty, error and zero look different from each other, and a failed save keeps the user's input.
- [ ] Motion respects `prefers-reduced-motion`.
- [ ] Captured the first viewport, lower sections and a 390x844 view (a common phone; 360 px above is the narrowest width to support).

Use the browser tool the project allows. If it lacks a capability, stop and ask. If it cannot set the viewport width, mark both mobile items not checked and tell the user. In Orca, `orca set device --name "iPhone 14" --worktree <selector>` gives a phone view.

## Next step

For effects, use `scroll-effects` or `css-scroll-driven-native`.

## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
