---
name: dark-mode-maker
description: Add light/dark theme switching with a circular reveal from the button location (View Transitions API with fallback), plus a neutral dark palette. Trigger phrases include "dark mode", "chế độ tối", "đổi theme có hiệu ứng", "theme toggle", or /dark-mode-maker.
---

# dark-mode-maker — animated light/dark theme switching

## When to use

A page needs a theme toggle that remembers the choice, follows the operating system until a choice is made, and avoids a flash of the wrong theme on load.

## Three parts

### 1. Color tokens (do not hard-code colors in components)

```css
:root { color-scheme: light dark; --bg: #ffffff; --fg: #111827; --muted: #6b7280; --line: #e5e7eb; --accent: #2563eb; }
:root[data-theme="dark"] { --bg: #0d1117; --fg: #e6edf3; --muted: #8b949e; --line: #30363d; --accent: #58a6ff; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg: #0d1117; --fg: #e6edf3; --muted: #8b949e; --line: #30363d; --accent: #58a6ff; } }
body { background: var(--bg); color: var(--fg); }
```

Use a neutral dark palette: very dark blue-gray backgrounds, never pure black `#000`; avoid pure white text; check normal text contrast is at least 4.5:1.

### 2. Prevent a flash on load (inline in `<head>`, before CSS)

```html
<script>try{var t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t}catch(e){}</script>
```

### 3. Toggle button and transition

```js
function applyTheme(next) { document.documentElement.dataset.theme = next; try { localStorage.setItem('theme', next); } catch {} }
function toggle(ev) {
  const dark = document.documentElement.dataset.theme === 'dark' || (!document.documentElement.dataset.theme && matchMedia('(prefers-color-scheme: dark)').matches);
  const next = dark ? 'light' : 'dark';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!document.startViewTransition || reduce) return applyTheme(next);
  const r = ev.currentTarget.getBoundingClientRect();
  const x = ev.clientX || r.left + r.width / 2, y = ev.clientY || r.top + r.height / 2;
  const radius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  document.startViewTransition(() => applyTheme(next)).ready.then(() =>
    document.documentElement.animate(
      { clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${radius}px at ${x}px ${y}px)`] },
      { duration: 500, easing: 'ease-in-out', pseudoElement: '::view-transition-new(root)' }));
}
```

```css
::view-transition-old(root), ::view-transition-new(root) { animation: none; mix-blend-mode: normal; }
```

## Rules

- Use a `<button aria-pressed>` or `role="switch"` with `aria-checked`, and provide a text label for screen readers.
- If `startViewTransition` is unavailable or reduced motion is enabled, switch immediately without animation.
- Images, charts, and shadows also need dark variants; visually check each key page.

## Pitfalls

- `localStorage` can throw (for example, in private browsing); always wrap access in try/catch.
- Set `data-theme` on `<html>`, not `<body>`, so `color-scheme` also applies to browser chrome such as scrollbars.

## Next step

Use `/playwright-verify`: capture both themes and measure contrast for primary text.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
