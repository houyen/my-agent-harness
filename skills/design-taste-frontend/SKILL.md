---
name: design-taste-frontend
description: Build a new, distinctive page or screen (landing page, portfolio, tool or content page). Read the brief, choose a design direction, and code with consistent type, color, and spacing. Trigger phrases include "thiết kế đẹp", "landing page", "portfolio", "đừng làm kiểu template AI", "design taste", or /design-taste-frontend. To audit or simplify an existing interface use `ui-ux-designer`; to restyle one use `redesign-existing-projects`.
---

# design-taste-frontend — intentional interface design

## Which skill

| Job | Skill |
|---|---|
| Build a new page or screen, or a new visual direction | this one |
| Audit an existing interface without touching code, or decide what to keep, merge or remove | `ui-ux-designer` (`mode: audit` or `plan`) |
| Restyle an existing interface while keeping its behavior | `redesign-existing-projects` |

Asked to review or audit: switch to `ui-ux-designer` with `mode: audit`. It applies this skill's rules.

## Precedence

The user's request, the project's `docs/UI-PROFILE.md`, its design system and its recorded decisions beat every rule in this skill. Name the rule you set aside and why.

## Workflow

1. **Read the brief:** what the product does, who uses it, and the page's primary action. Decide the page format: brand or story page (a hero may fit) versus tool or content page (open straight into the content). If details are missing, ask at most three questions.
2. **Choose one direction** and state it in one sentence (for example, “editorial, generous whitespace, large serif type”). Every later decision should support it.
3. **Set the design system before coding:** type scale, palette, spacing rhythm, corner radius, and depth. Store them as CSS variables.
4. **Build the real content structure:** use real copy, not “Lorem ipsum” or “Feature One”.
5. **Apply [references/format-and-clutter-rules.md](references/format-and-clutter-rules.md)** (taste: opening screen, type, clutter, color, copy).
6. **Run [references/defect-checks.md](references/defect-checks.md)** on the rendered page, then the checklist below, and revise.

## Minimum system

- **Typography:** at most two type families. Use a fixed scale (for example, ratio 1.25: 14, 16, 20, 25, 31, 39, 49). This is the whole page's scale, headings included; body text uses at most three of its steps. Use `clamp()` for headings. Keep lines to 55–75 characters and body `line-height` at 1.5. Use `tabular-nums` for numbers.
- **Color:** one background, one text color, one accent, and two or three grays. Derive other colors from these. Text contrast must be at least 4.5:1.
- **Spacing:** multiples of 4 or 8 px. Section spacing should exceed spacing within a section.
- **Layout:** use a clear grid (12 columns or 2–3 columns) and consistent left alignment. Break the grid deliberately in one place only.
- **Motion:** short (150–400 ms) and meaningful (entrance, exit, or feedback). Always respect `prefers-reduced-motion`.

## Avoid “AI template” patterns

- Purple-blue gradients on white, with every card sharing large rounded corners and the same soft shadow.
- Centered hero followed by three icon cards, three-tier pricing, and repeated calls to action.
- Emoji as icons, invented metrics (“10K+ users”), or fabricated testimonials.
- Uniform type sizes and weights with no visual emphasis.
- Hover or scroll effects on every element.

## Pre-delivery checklist

Mark each item pass, fail or not checked. An item you could not observe is not checked, never pass.

- [ ] Squint or blur the page: the reading order should remain clear.
- [ ] Text has sufficient contrast in every theme the product ships (one theme: check that one).
- [ ] Keyboard users can reach every button and link, and can see focus.
- [ ] At 360 px there is no horizontal scrolling; images have `width`/`height` or `aspect-ratio`.
- [ ] Each screen has exactly one prominent primary action. On a phone, a short form shows it on the first screen.
- [ ] Every route uses the same header layout at a given width.
- [ ] Loading, empty, error and zero look different from each other, and a failed save keeps the user's input.
- [ ] Nothing on the "Cut these" list remains.
- [ ] Sections below the fold keep the ambition of the first screen.
- [ ] Captured the first viewport, lower sections and a 390x844 view (a common phone; 360 px above is the narrowest width to support).

Use the browser tool the project allows. If it lacks a capability, stop and ask. If it cannot set the viewport width, mark both mobile items not checked and tell the user.

## Next step

For effects, use `scroll-effects` or `css-scroll-driven-native`.

## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
