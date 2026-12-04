---
name: css-scroll-driven-native
description: Create CSS-only scroll animations with animation-timeline scroll()/view() and animation-range, without JavaScript. Trigger phrases include "css scroll driven animation", "animation-timeline", "thanh tiến độ cuộn bằng CSS", "reveal khi cuộn không JS", or /css-scroll-driven-native. Progressive enhancement; for reliable cross-browser support use `scroll-effects`.
---

# css-scroll-driven-native — native CSS scroll animations

## When to use

- Tie an effect to scroll progress without JavaScript or main-thread work.
- Accept that Firefox and Safari may not support it yet; content must remain readable without animation.
- For reliable support across browsers, use `scroll-effects` (IntersectionObserver).

## Two timeline types

| Timeline | Attached to | Use |
|---|---|---|
| `scroll()` | A scroller's progress (nearest scrolling ancestor by default) | Page progress bar, shrinking header |
| `view()` | An element's visibility in the viewport | Reveal, element-based parallax |

## Example

```css
@keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes rise { from { opacity: 0; translate: 0 2rem; } to { opacity: 1; translate: 0 0; } }

@supports (animation-timeline: scroll()) {
  .progress {
    position: fixed; inset: 0 0 auto 0; height: 4px;
    transform-origin: 0 50%;
    animation: grow linear both;
    animation-timeline: scroll(root block);
  }
  .reveal {
    animation: rise linear both;
    animation-timeline: view();
    animation-range: entry 0% cover 30%;
  }
}

@media (prefers-reduced-motion: reduce) {
  .progress, .reveal { animation: none; }
}
```

## Rules

1. Put all animation declarations inside `@supports (animation-timeline: scroll())`. Outside that block, elements must be in their final readable state.
2. Use `animation-timing-function: linear`; easing makes progress drift from scroll position.
3. Use `animation-fill-mode: both` (the `both` shorthand) to retain start and end states.
4. Range values include `entry`, `exit`, `cover`, and `contain`; for example, `animation-range: entry 0% cover 40%`.
5. Animate only `transform`, `opacity`, `translate`, `scale`, or `filter`. Avoid `width` and `top`.
6. Disable animation when `prefers-reduced-motion: reduce` applies.

## Pitfalls

- `overflow: hidden` on an ancestor makes `view()` measure against that ancestor rather than the viewport.
- A later `animation` shorthand overrides an earlier `animation-timeline`; declare the timeline after the shorthand.
- Set manual timeline names (`view-timeline-name`, `timeline-scope`) only when the effect is attached to another element.

## Next step

Use `/playwright-verify` in Chromium; name the browser you checked in the report.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
