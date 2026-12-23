---
name: redesign-existing-projects
description: Restyle an existing website or app without breaking behavior: find generic patterns and revise the presentation in layers. Trigger phrases include "redesign", "làm đẹp lại trang này", "nâng cấp giao diện", or /redesign-existing-projects. For a new page use `design-taste-frontend`; for an audit without code changes, or to decide what to remove, use `ui-ux-designer`.
---

# redesign-existing-projects — controlled interface upgrades

Principle: **do not change behavior**. Each pass changes presentation only and has before/after screenshots.

Read `~/.claude/taste/TASTE.md` first if it exists: approved entries there beat the defaults below. When the user corrects the look, use `learn-taste`.

## Workflow

1. **Capture the current state** at 360, 768, and 1280 px with the browser tool the project allows. Save these as the baseline. If the tool lacks a capability, stop and ask.
2. **Audit** using the table below; record each issue on one line with location, problem, and severity (high/medium/low).
3. **Lock tokens:** gather scattered colors, type sizes, and spacing values into CSS variables before changing the interface.
4. **Revise in layers**, with one small commit per layer: typography → spacing → color → layout → motion.
5. **Compare before/after screenshots** and rerun project tests. If behavior changes, treat it as a bug and return to step 4.

## Audit table

| Layer | Signs of a problem | Fix |
|---|---|---|
| Typography | Many odd sizes, body lines over 75 characters, tight `line-height` | Scale, `max-width: 65ch`, `line-height: 1.5` |
| Spacing | Arbitrary values (13px, 22px) | Multiples of 4 or 8; section spacing exceeds internal spacing |
| Color | Too many accents, low contrast, absolute black/white | One accent, tinted grays, contrast ≥ 4.5:1 |
| Layout | Every block has equal weight, excessive centering | Create one focal point; left-align long text |
| Components | Cards share large radii and shadows, emoji icons | One radius style, one depth, consistent icon family |
| States | Missing hover, focus, disabled, loading, empty, or error states | Add all required states |
| Motion | Effects everywhere, reduced motion ignored | Keep only meaningful motion and add `prefers-reduced-motion` |
| Accessibility | No focus ring, missing `alt`, buttons built as `div` | Visible focus, `alt`, semantic elements |

## Rules

- Do not rename classes, IDs, or `data-*` attributes used by tests or JS unless updating those consumers at the same time.
- Do not add a UI library just to change appearance; use the project's existing CSS.
- Preserve original content. Put proposed copy edits in a separate list; do not make them yourself.
- Stop and ask when a change requires a brand decision (logo, primary color).

## Next step

When done, use `/qc-code`, then `/verify-before-commit`.

## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
