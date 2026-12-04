---
name: tour-guide
description: Build a custom product tour with a dim overlay and spotlight around each target, without a library. Trigger phrases include "tour guide", "onboarding tour", "hướng dẫn trong app", "spotlight tour", "walkthrough", or /tour-guide. Suitable for React or Next.js with Tailwind; the concept also works in plain JS.
---

# tour-guide — build a custom spotlight product tour

## Idea

- Mark targets with a stable attribute such as `data-tour="name"`.
- Each route defines a list of stops (`spots`): `{ target, label, side }`.
- A fixed full-screen `div` is the overlay. Position a spotlight `div` over the target using `getBoundingClientRect()` and `box-shadow: 0 0 0 9999px rgba(0,0,0,.6)` to dim the rest of the page.
- A tap or click closes the tour (or advances to the next step for a multi-step tour).

## Code (condensed React example)

```tsx
type Spot = { target: string; label: string };
export function Tour({ spots, onClose }: { spots: Spot[]; onClose: () => void }) {
  const [rects, setRects] = useState<(DOMRect | null)[]>([]);
  const measure = useCallback(() => {
    setRects(spots.map(s => document.querySelector(`[data-tour="${s.target}"]`)?.getBoundingClientRect() ?? null));
  }, [spots]);

  useLayoutEffect(() => {
    measure();
    const prev = document.documentElement.style.overflow;
    document.documentElement.style.overflow = 'hidden';
    addEventListener('resize', measure);
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    addEventListener('keydown', esc);
    return () => { document.documentElement.style.overflow = prev; removeEventListener('resize', measure); removeEventListener('keydown', esc); };
  }, [measure, onClose]);

  return (
    <div role="dialog" aria-modal="true" aria-label="Guided tour" onClick={onClose} className="fixed inset-0 z-[1000]">
      {rects.map((r, i) => r && (
        <div key={i} className="absolute rounded-lg pointer-events-none"
             style={{ left: r.left - 6, top: r.top - 6, width: r.width + 12, height: r.height + 12, boxShadow: i === 0 ? '0 0 0 9999px rgba(0,0,0,.6)' : '0 0 0 2px #fff' }}>
          <span className="absolute left-0 top-full mt-2 whitespace-nowrap rounded bg-white px-2 py-1 text-sm text-black">{spots[i].label}</span>
        </div>
      ))}
      <p className="absolute bottom-6 left-1/2 -translate-x-1/2 rounded-full bg-white/90 px-4 py-2 text-sm text-black">Tap to close</p>
    </div>
  );
}
```

Only the first spotlight casts the dimming shadow; later spots have a bright outline. For a step-by-step tour, retain the current step index and show only one spot.

## Rules

- Remeasure on resize and after layout settles; do not use fixed coordinates.
- Lock scrolling while the tour is open and restore the prior value when it closes.
- Support `Esc`, `role="dialog"`, and `aria-modal`; return focus to the launch button on close.
- Show once per user by storing a flag in `localStorage`, wrapped in try/catch.
- If a target is covered or missing (`null`), skip that stop without error.
- Prevent tooltip overflow: if `r.bottom + tooltip height > innerHeight`, place it above.

## Next step

Use `/playwright-verify` at 360 px and 1280 px: capture the open tour and confirm it does not cover the primary action.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
