---
name: mask-reveal-transition
description: Reveal images through organic CSS masks (ink-like radial mask progress tied to scroll) or a pinned split screen (fixed image on the left, scrolling text on the right, image changes via mask). Trigger phrases include "mask reveal", "loang mực", "ink reveal", "chuyển ảnh bằng mask", "split screen sticky", or /mask-reveal-transition.
---

# mask-reveal-transition — reveal images with CSS masks

Use plain CSS plus a small JS snippet to update a variable. No WebGL or canvas.

## Example 1: radial reveal driven by scroll progress

Stack two images; mask the top image with a `radial-gradient` whose radius follows `--p` (0 to 100).

```css
.reveal { position: relative; height: 100vh; }
.reveal img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.reveal .top {
  --p: 0;
  mask-image: radial-gradient(circle at 50% 50%, #000 calc(var(--p) * 1%), transparent calc(var(--p) * 1% + 12%));
  -webkit-mask-image: radial-gradient(circle at 50% 50%, #000 calc(var(--p) * 1%), transparent calc(var(--p) * 1% + 12%));
}
```

```js
const el = document.querySelector('.reveal'), top = el.querySelector('.top');
let ticking = false;
addEventListener('scroll', () => {
  if (ticking) return; ticking = true;
  requestAnimationFrame(() => {
    const r = el.getBoundingClientRect();
    const p = Math.min(1, Math.max(0, -r.top / (r.height - innerHeight)));
    top.style.setProperty('--p', (p * 110).toFixed(2));   // 110 lets the reveal cover the corners
    ticking = false;
  });
}, { passive: true });
```

The container should be taller than the viewport (for example, `height: 250vh`) and contain a sticky child with `position: sticky; top: 0; height: 100vh`.

## Example 2: pinned split screen

The left column uses `position: sticky; top: 0; height: 100vh` and contains a stack of images. The right column contains text panels, each 100vh tall. An `IntersectionObserver` (threshold 0.6) sets `data-active` on the visible panel; the corresponding image gets `.on` to open its mask (`--p` transitions from 0 to 110 using `@property`).

```css
@property --p { syntax: '<number>'; inherits: false; initial-value: 0; }
.stack img { transition: --p .9s ease; }
.stack img.on { --p: 110; }
```

## Rules

- Always include `-webkit-mask-image` alongside the standard property.
- Disable motion for `prefers-reduced-motion: reduce`: show the target image immediately.
- Give images meaningful `alt` text; do not put text inside images.
- Use images with the same aspect ratio so the mask does not reveal an edge.

## Pitfalls

- Animate a CSS variable on only one element: multiple large mask layers can reduce FPS on 4K displays.
- An ancestor with `overflow: hidden` prevents `sticky` from working.

## Next step

Use `/playwright-verify`: capture at `--p` = 0, 55, and 110.

## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
