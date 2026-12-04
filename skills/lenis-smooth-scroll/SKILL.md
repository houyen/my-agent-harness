---
name: lenis-smooth-scroll
description: Install Lenis for physics-based page scrolling and synchronize it with GSAP ScrollTrigger using one shared RAF loop. Trigger phrases include "lenis", "smooth scroll", "cuộn mượt", "lenis gsap", or /lenis-smooth-scroll.
---

# lenis-smooth-scroll — synchronize Lenis and GSAP to one frame loop

## Install

```bash
pnpm add lenis gsap
```

## Code

```js
import Lenis from 'lenis';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
gsap.registerPlugin(ScrollTrigger);

const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
if (!reduce) {
  const lenis = new Lenis({ autoRaf: false, lerp: 0.1, smoothWheel: true });
  lenis.on('scroll', ScrollTrigger.update);                 // ScrollTrigger reads the Lenis position
  gsap.ticker.add((t) => lenis.raf(t * 1000));              // GSAP is the sole driver
  gsap.ticker.lagSmoothing(0);                              // avoid compensating and stuttering on tab return
}
```

```css
html.lenis, html.lenis body { height: auto; }
.lenis.lenis-smooth { scroll-behavior: auto !important; }
.lenis.lenis-stopped { overflow: hidden; }
[data-lenis-prevent] { overscroll-behavior: contain; }
```

## Rules

1. Use a single RAF loop. With GSAP, set `autoRaf: false` and call `lenis.raf` from `gsap.ticker`. Without GSAP, leave `autoRaf: true`.
2. When `prefers-reduced-motion` applies, do not initialize Lenis.
3. For anchor scrolling, use `lenis.scrollTo('#id', { offset: -80 })`, not `scrollIntoView`.
4. Add `data-lenis-prevent` to nested scroll areas (modals, lists).
5. When opening a modal, call `lenis.stop()`; when closing it, call `lenis.start()`.
6. In an SPA, call `lenis.destroy()` when removing a page and reinitialize it on entry.

## Pitfalls

- Two scrolling sources (Lenis + CSS `scroll-behavior: smooth`) can conflict and stutter; remove the second one.
- If ScrollTrigger is created before Lenis, it measures incorrectly; initialize Lenis first, then call `ScrollTrigger.refresh()`.
- `position: sticky` fails inside a container whose `overflow` is not `visible`.

## Next step

Use `/playwright-verify`: compare wheel and anchor scrolling, then check that modal scrolling is contained.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
