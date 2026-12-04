---
name: svg-stroke-reveal
description: Animate SVG strokes as the page scrolls or when an element enters view (stroke-dasharray and stroke-dashoffset, measured with getTotalLength). Trigger phrases include "vẽ svg khi cuộn", "svg stroke draw", "logo vẽ dần", "path animation", "stroke-dashoffset", or /svg-stroke-reveal.
---

# svg-stroke-reveal — draw an SVG stroke over time

For a `<path>` of length `L`, set `stroke-dasharray: L` (one dash as long as the path) and `stroke-dashoffset: L` (move the dash out of view). Reducing the offset to 0 reveals the path.

## Drive by scroll

```html
<svg viewBox="0 0 400 200" aria-hidden="true"><path class="draw" d="M10 150 C 100 10, 200 190, 390 40" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
```

```js
const path = document.querySelector('.draw');
const L = path.getTotalLength();
path.style.strokeDasharray = L;
path.style.strokeDashoffset = L;

const host = path.closest('svg');
let raf = 0;
function update() {
  raf = 0;
  const r = host.getBoundingClientRect();
  const p = Math.min(1, Math.max(0, (innerHeight - r.top) / (innerHeight + r.height)));
  path.style.strokeDashoffset = L * (1 - p);
}
addEventListener('scroll', () => { if (!raf) raf = requestAnimationFrame(update); }, { passive: true });
update();
```

## Draw once when entering the viewport

```css
.draw { transition: stroke-dashoffset 1.2s ease; }
```

```js
new IntersectionObserver((es, io) => es.forEach(e => {
  if (e.isIntersecting) { e.target.style.strokeDashoffset = 0; io.unobserve(e.target); }
}), { threshold: 0.4 }).observe(path);
```

## Rules

- Measure `getTotalLength()` after the SVG is in the DOM; recalculate on resize if using `vector-effect` or scaling.
- For multiple paths, stagger `transition-delay` or divide progress among the paths.
- For reduced motion, set `stroke-dashoffset: 0` immediately; do not animate.
- This works only for stroked paths. Filled shapes need a final `fill-opacity` transition.
- Without JS, the path must remain visible: add `<noscript><style>.draw{stroke-dashoffset:0!important}</style></noscript>`.

## Pitfalls

- `<line>`, `<circle>`, and `<rect>` also support `getTotalLength()`; `<g>` does not.
- `stroke-linecap: round` can leave a dot at the start when the offset is near `L`; set it to `L + 1`.

## Next step

Use `/playwright-verify`: capture at 0%, 50%, and 100% scroll.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
