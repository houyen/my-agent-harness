---
name: design-taste-frontend
description: Build a distinctive landing page, portfolio, or redesign. Read the brief, choose a design direction, and code with consistent type, color, and spacing. Trigger phrases include "thiết kế đẹp", "landing page", "portfolio", "đừng làm kiểu template AI", "design taste", or /design-taste-frontend. Use `redesign-existing-projects` to upgrade an existing interface.
---

# design-taste-frontend — intentional interface design

## Workflow

1. **Read the brief:** what the product does, who uses it, and the page's primary action. If details are missing, ask at most three questions.
2. **Choose one direction** and state it in one sentence (for example, “editorial, generous whitespace, large serif type”). Every later decision should support it.
3. **Set the design system before coding:** type scale, palette, spacing rhythm, corner radius, and depth. Store them as CSS variables.
4. **Build the real content structure:** use real copy, not “Lorem ipsum” or “Feature One”.
5. **Review against the checklist below, then revise.**

## Minimum system

- **Typography:** at most two type families. Use a fixed scale (for example, ratio 1.25: 14, 16, 20, 25, 31, 39, 49). Use `clamp()` for headings. Keep lines to 55–75 characters and body `line-height` at 1.5.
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

- [ ] Squint or blur the page: the reading order should remain clear.
- [ ] Text has sufficient contrast in both themes when dark mode exists.
- [ ] Keyboard users can reach every button and link, and can see focus.
- [ ] At 360 px there is no horizontal scrolling; images have `width`/`height` or `aspect-ratio`.
- [ ] Each page has exactly one prominent primary action.

## Next step

For upgrading an existing page, use `redesign-existing-projects`. For effects, use `scroll-effects` or `css-scroll-driven-native`. Verify with `/playwright-verify`.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
