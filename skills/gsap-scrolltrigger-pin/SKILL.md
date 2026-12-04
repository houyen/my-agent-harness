---
name: gsap-scrolltrigger-pin
description: Pin a section and convert vertical scrolling into a horizontal track with GSAP ScrollTrigger (pin, scrub, track xPercent). Trigger phrases include "gsap scrolltrigger", "pin section", "cuộn ngang", "horizontal scroll section", or /gsap-scrolltrigger-pin.
---

# gsap-scrolltrigger-pin — convert vertical scrolling into a pinned horizontal track

## Mechanism

Pin a `section` while it is in view. Inside it, a horizontal `track` holds N slides. A tween moves the track left by the overflow distance, tied to scroll progress (`scrub`). The scroll distance (`end`) equals the track's length.

## Code

```html
<section class="hs"><div class="hs__track"><article class="hs__slide">…</article>…</div></section>
```

```css
.hs { overflow: hidden; }
.hs__track { display: flex; width: max-content; }
.hs__slide { flex: 0 0 100vw; min-height: 100vh; }
```

```js
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
gsap.registerPlugin(ScrollTrigger);

const mm = gsap.matchMedia();
mm.add('(min-width: 768px) and (prefers-reduced-motion: no-preference)', () => {
  const track = document.querySelector('.hs__track');
  const dist = () => track.scrollWidth - innerWidth;
  gsap.to(track, {
    x: () => -dist(),
    ease: 'none',
    scrollTrigger: {
      trigger: '.hs',
      pin: true,
      scrub: 1,
      start: 'top top',
      end: () => '+=' + dist(),
      invalidateOnRefresh: true,
      anticipatePin: 1,
    },
  });
});
```

## Rules

- Use `gsap.matchMedia()`: on narrow screens or with `prefers-reduced-motion: reduce`, stack slides vertically as normal.
- Express size-dependent values as functions (`x: () => …`) and enable `invalidateOnRefresh` so resize recalculates them.
- Use `ease: 'none'` for a `scrub`-linked tween; easing skews scroll progress.
- Do not put the pinned element inside a parent with `transform`; pinning uses `position: fixed` and will break.
- If Lenis is present, synchronize it as described in `lenis-smooth-scroll`; do not run two RAF loops.

## Pitfalls

- Late-loading images change `scrollWidth`: call `ScrollTrigger.refresh()` after they load.
- Create ScrollTriggers below the pinned section after its trigger; creation order determines their `start` positions.
- For unexpected horizontal scrolling, check whether `100vw` plus the vertical scrollbar causes `body` overflow.

## Next step

Use `/playwright-verify`: scroll to 0%, 50%, and 100% of the pinned section and capture screenshots.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
