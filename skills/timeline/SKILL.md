---
name: timeline
description: Build a vertical timeline component with plain HTML, CSS, and JS for changelogs, histories, roadmaps, or archives. Milestones reveal on scroll; layout changes at 768 px. Trigger phrases include "làm timeline", "dòng thời gian", "changelog dạng timeline", "roadmap timeline", or /timeline. Do not use for diagrams with many relationships.
---

# timeline — vertical timeline component

## Structure

Use an ordered `<ol>`; each milestone is an `<li>` containing a date (`<time datetime>`), title, and description. Draw the vertical axis with `::before`. On mobile, place the axis at the left. At 768 px and above, center the axis and alternate milestones on both sides.

```html
<ol class="tl">
  <li class="tl__item"><time datetime="2026-11-27">27 Nov 2026</time><h3>Title</h3><p>Short description.</p></li>
</ol>
```

```css
.tl { --line: color-mix(in srgb, currentColor 25%, transparent); list-style: none; margin: 0; padding: 0 0 0 1.5rem; position: relative; }
.tl::before { content: ""; position: absolute; left: .45rem; top: 0; bottom: 0; width: 2px; background: var(--line); }
.tl__item { position: relative; padding: 0 0 2rem 1rem; opacity: 0; translate: 0 1rem; transition: opacity .5s, translate .5s; }
.tl__item::before { content: ""; position: absolute; left: -1.5rem; top: .35rem; width: .75rem; height: .75rem; border-radius: 50%; background: currentColor; }
.tl__item.is-in { opacity: 1; translate: 0 0; }
.tl__item time { font-size: .85rem; opacity: .7; }

@media (min-width: 768px) {
  .tl { padding: 0; }
  .tl::before { left: 50%; translate: -50% 0; }
  .tl__item { width: 50%; padding: 0 2.5rem 2.5rem 0; text-align: right; }
  .tl__item:nth-child(even) { margin-left: 50%; padding: 0 0 2.5rem 2.5rem; text-align: left; }
  .tl__item::before { left: auto; right: -.375rem; }
  .tl__item:nth-child(even)::before { right: auto; left: -.375rem; }
}

@media (prefers-reduced-motion: reduce) { .tl__item { opacity: 1; translate: none; transition: none; } }
```

```js
const io = new IntersectionObserver((es) => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('is-in'); io.unobserve(e.target); } }), { threshold: 0.2 });
document.querySelectorAll('.tl__item').forEach(el => io.observe(el));
```

## Rules

- Put newest entries first for a changelog and oldest first for a history; choose one order and state it.
- Content must remain readable without JS: show `.tl__item` in `<noscript><style>` or hide it only when `html.js` is present.
- Store dates in ISO format in `<time datetime>`; display them in the page's language.
- Data from JSON/Markdown can be rendered in a build loop; do not stuff content into JS.

## Next step

Use `/playwright-verify` at 360 px and 1280 px.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
