# Format and clutter rules

These are taste rules, not measured results and not accessibility requirements. The precedence in `SKILL.md` applies. Real defects are in [defect-checks.md](defect-checks.md).

## 1. Pick the opening screen by page format

- **Open straight into content** for news, blogs, dashboards, documentation, directories, utility tools and résumés. Put the masthead, story grid, workspace or document sheet in the first viewport. Never push the real content below a full-height banner.
- **A hero is allowed** for brands, products, storefronts, events, portfolios and long-form stories. Even then:
  - Do not split it into a half-width headline column beside a media box. This does not apply when the box is the tool itself (an input form, a search field).
  - Let the headline or the lead visual use the full width, the centre, or depth.
  - Use at most one or two short supporting lines (about 25 words) and one primary action.
  - Do not end the hero with a row of three or four stats or specs.
- Carry the same level of craft below the first screen. Vary the pacing (full-bleed stage, tool, asymmetric split, reading block) instead of falling back to rows of three cards.

## 2. Type details

- Body text uses at most three sizes. Tell subheadings, buttons and labels apart by weight, family and colour, not by extra in-between sizes. Hero display type and the brand wordmark are exempt. A dense dashboard or data table may add a fourth size, and a dense data grid on a phone a fifth.
- Keep body paragraphs and lists at one size. No oversized lead paragraph above smaller ones.
- Show numbers (prices, timers, counts) with `font-variant-numeric: tabular-nums` in the body font. Add a monospace family only for code, documentation or terminal tools.
- Use sentence case for labels and table headers. No tracked-out ALL CAPS micro-labels.
- Nothing under 13 px above the fold. Cells of a dense data grid on a phone may go lower, never under 11 px. Both numbers are conventions: accessibility standards set no minimum font size.
- Text with stacked diacritics (Vietnamese) needs `line-height` of at least 1.1, even for display sizes.

## 3. Cut these

- Eyebrow or kicker lines above a heading. Start the section with the heading.
- Decorative chips, badges and category tags of any shape. A label that carries data (a status, a category needed to read a table or list) is not decorative.
- Numbered headings (`01`, `02`, Roman numerals) used as ornament. Real order keeps its numbers: legal clauses, instruction steps, ranked results. Fake "LIVE" dots, "scroll" cues and rotated edge text.
- A second button next to every primary button. Give each content section at most one primary action.
- Clusters of bordered buttons for choosing a mode, size or filter. Use a segmented toggle, tabs, radios, a switch or a `<select>`.
- Cards inside cards. Group with spacing, a 1 px divider or a surface tint.
- `transition: all`. Name the properties and animate `transform`, `opacity` or `clip-path`. No `ease-in` on interactive transitions. No idle bobbing loops.

## 4. Colour defaults to question

Models drift to cream or beige with terracotta, and to dark slate with a neon purple glow. Seeing one is a question to ask (did the brief or the brand choose it?), not a violation on its own. If nothing chose it, look at the subject's real materials and audience, and consider bold colour blocking, deep dark tones (roast, forest, ink, marine), cool stone or silver, light pastels, or plain gallery white.

## 5. Copy and images

- Say what the product does and what the visitor gets. Lead headings with the benefit, not a raw spec.
- Cut filler and stacked adjectives ("seamless", "elevate", "reimagined"), and fourth-wall remarks about the design.
- Vietnamese filler to cut (a judgement list, not measured): "trải nghiệm liền mạch", "nâng tầm", "đột phá", "tối ưu toàn diện", "tất cả trong một", "tái định nghĩa", "dễ dàng hơn bao giờ hết", "mở khóa tiềm năng", "tùy biến linh hoạt", "an tâm tuyệt đối".
  Replace each with a task verb plus what the user gets: "Dán mã sự kiện để xem payload và gửi lại", not "Trải nghiệm liền mạch". Use a number only if the brief or the product supplies it; never invent one.
- Keep a headline in one piece. No `<br><em>` italic splits.
- Never guess external image URLs. Never write machine-local file paths. Use project-relative assets from the user, or inline SVG, CSS or canvas visuals.
- Skip decorative photos inside dense workspaces where they compete with controls.
- Keep native scrolling on tools, feeds, recipes, data views and menus. Use scroll-linked storytelling only where it serves the content.

## 6. Verify

Capture the first viewport and the sections below it at desktop height, plus a 390x844 mobile view. Check: one-line desktop navigation, no text colliding with visuals, no horizontal overflow, no clipped display words, and the same ambition from the first screen to the footer.

Origin: ideas adapted and rewritten from `google-gemini/demolab` `skills/gemini-frontend-design` (Apache-2.0, commit `482f4ef68d6faf4daca4443aca7a63d073f8f21d`). No text copied. See `skills/NOTICE.md`.
