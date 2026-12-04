---
name: scroll-effects
description: >-
  Browse and adapt 64 original scroll effects from Rheinmir/uiux-asset (freefrontend/CodePen, MIT), or use seven lightweight vanilla patterns: reveal-on-scroll, staggered text,
  scroll highlight, sticky shrink nav, scroll-to-top, scrollspy TOC, and light data-speed parallax.
  Vanilla HTML/CSS/JS; respects prefers-reduced-motion. Trigger phrases include "hiệu ứng scroll",
  "scroll reveal", "scroll to top", "scrollspy", "parallax nhẹ", "highlight khi cuộn", or
  /scroll-effects. Unlike `blur` (GPU-heavy WebGL image transitions) and `timeline` (milestone component),
  this covers lightweight everyday scroll effects without dependencies.
metadata:
  design-standard: "solid-what-how/1"
  contract-version: "1.0.0"
---

# Skill: scroll-effects

A hub for **64 original effects** (freefrontend/CodePen, MIT) in `Rheinmir/uiux-asset`; browse the gallery and copy the original file. It also includes seven lightweight, hand-written vanilla effects in `assets/` for projects that cannot use external libraries.

## WHAT

### Purpose and context
- **Purpose:** add lightweight scroll effects to a page. By default, copy an original file from `Rheinmir/uiux-asset`; if external libraries are prohibited, use one of the seven vanilla patterns in `assets/`.
- **Triggers:** reveal on scroll, staggered text, attention highlights, shrinking navigation, back-to-top buttons, section-aware table of contents, or light parallax.
- **Vietnamese triggers:** "hiệu ứng scroll", "scroll to top", "scrollspy", "parallax", "reveal khi cuộn".
- **Non-goals:** cinematic GPU-heavy image transitions (`blur`), milestone timelines (`timeline`), or complex GSAP ScrollTrigger pinned horizontal sections (outside this lightweight skill; tell the user).

### Mental model
`effect request → 64 original gallery items (default, copy original file) or seven vanilla patterns (when external files are prohibited) → adapt tokens to design.md → one IntersectionObserver + one rAF-throttled scroll listener → reduced motion disables effects → verify with playwright`. Route to a related skill when a gallery item belongs to one.

### Input and output contract
| | Field | Required? | Meaning |
|---|---|---|---|
| In | Desired effect | yes | One of seven patterns or a gallery item |
| In | Project constraints | no | Whether external libraries/files are allowed; whether `design.md` exists |
| Out | Effect file in the project | yes | Original file copied intact (preserving its opening attribution comment) or adapted vanilla asset |
| Out | Verification evidence | yes | Before/after-scroll screenshots, `.is-in` appears, no horizontal overflow |

### Rules and capabilities
- RULE-01 (MUST): For `prefers-reduced-motion: reduce`, disable all motion: CSS shows `.is-in` immediately without transition, and JS skips smooth scrolling and parallax (already implemented in assets; do not remove this branch while adapting).
- RULE-02 (MUST): Share one `IntersectionObserver` across reveal, stagger, highlight, and TOC (already combined in `scroll-effects.js`); do not create four observers.
- RULE-03 (MUST): Use one rAF-throttled scroll listener; nav, back-to-top, and parallax read the same `scrollY` once per frame. Do not attach three separate `scroll` listeners.
- RULE-04 (MUST): Verify with `playwright-verify`: capture before/after scrolling, assert `.is-in` appears, and measure that parallax creates no horizontal overflow.
- RULE-05 (MUST): When adapting to a project with `design.md`, change color/spacing tokens but preserve `data-se-*` names (the JS depends on them).
- Capabilities: access external galleries/repository assets or local assets, write project frontend files, and run a headless browser over local HTTP.

### Failure boundaries
- Heavy WebGL, milestone timelines, or complex GSAP pin sections are **blocked** outside this skill; explain and direct the user to the appropriate skill.
- If the gallery/repository is unreachable or external libraries are prohibited, use the seven vanilla patterns; this is not a failure.
- If Playwright verification does not find `.is-in` or detects horizontal overflow, mark **failed**, fix the issue, and verify again.

## HOW

### Main workflow
| Step | Type | Inputs | Action | Outputs/exit | Failure/next |
|---|---|---|---|---|---|
| W01 | judgment | Request | Match scope (not blur/timeline/GSAP pin) | In-scope effect | Out of scope → blocked |
| W02 | judgment | Project constraints | Select source: original gallery (default) or vanilla `assets/` (B01) | Source selected | — |
| W03 | effect | Source | For original: open live demo → copy exact `.html` (+ `_assets/` if referenced) → keep attribution comment → change content/images/colors only | Project file | — |
| W04 | effect | `design.md` | Adapt color/spacing tokens; preserve `data-se-*` and reduced-motion branch | Adapted file | — |
| W05 | deterministic | Page served over HTTP | `playwright-verify`: capture before/after scrolling, assert `.is-in`, measure overflow | PASS | FAIL → fix, repeat W05 |

Detailed steps (source of truth for W01–W05):

#### Original implementations — use these FIRST (copy the exact file; do not rewrite it)
The author's **verbatim original code** (public CodePen = MIT) is in the external **`Rheinmir/uiux-asset`** repository; the live gallery is https://rheinmir.github.io/uiux-asset/scroll-effects/ . Open the live demo to see the correct effect, copy its exact `.html` file (and `_assets/` directory if referenced) into the project, keep the opening attribution comment, and change content/images/colors only. Run locally over HTTP, never with `file://`.

If you need the entire set offline: `git clone --depth 1 https://github.com/Rheinmir/uiux-asset`.

Browse all 64 gallery entries (filter by name, technique, or author), then route to a corresponding child skill when applicable.

The `assets/` in this skill are condensed, hand-written vanilla versions. Use them only when the project cannot use external libraries; otherwise prefer the original gallery above.

#### Assets
`assets/demo.html` is a demo combining all seven patterns; `assets/scroll-effects.css` and `assets/scroll-effects.js` provide their implementation. Read and adapt them, including classes/tokens to the project's `design.md` where present.

### Branches
| ID | Kind | Guard | Behavior | Skip / failure | Rejoin |
|---|---|---|---|---|---|
| B01 | conditional_required | Project cannot use external libraries/files | Use the seven vanilla patterns in `assets/` (Reference below) instead of the originals | If external files are allowed, use the gallery originals | W04 |
| B02 | user_optional | Need the full original set offline | `git clone --depth 1` the `Rheinmir/uiux-asset` repository | — | W03 |
| B03 | conditional_required | Gallery item belongs to a child skill | Route to the relevant child skill | — | Child skill |

### Validation and stopping
Serve over local HTTP (never `file://`). PASS when Playwright captures before/after scrolling, `.is-in` appears, there is no horizontal overflow, and all elements appear immediately under reduced motion. Stop on PASS; on FAIL, fix and verify again.

### Examples
- **Positive:** "add back-to-top + scrollspy to the docs page; external libraries are prohibited" → B01 uses `[data-se-top]` + `[data-se-toc]` from `assets/`, adapts tokens to `design.md`, preserves `data-se-*` → Playwright confirms the button appears when `scrollY > innerHeight` and the TOC link receives `.is-active`.
- **Boundary/failure:** "build a GSAP-style pinned horizontal section" → outside this lightweight skill; explain the scope and do not approximate it with `data-se-parallax`.

### Reference — seven patterns (minimal markup and mechanism)

#### 1. Reveal on scroll — `[data-se-reveal]`
Fade and move an element slightly as it enters the viewport.
```html
<div data-se-reveal>Reveals as you scroll into view</div>
```
`IntersectionObserver` adds `.is-in` → CSS transitions `opacity/translateY`. Gallery scroll-effects #9 (Animated Scroll Highlight Annotations) is a reference for the use case only; do not use its code.

#### 2. Staggered text — `[data-se-stagger]`
Reveal text lines in sequence.
```html
<h2 data-se-stagger>
  <span>First line</span><span>Second line</span><span>Third line</span>
</h2>
```
JS assigns `--i` to each `span` → CSS `transition-delay: calc(var(--i) * 90ms)`. Split only existing child elements; do not split text nodes (keep the DOM simple and avoid accessibility issues).

#### 3. Scroll highlight — `[data-se-highlight] > mark`
Highlight a key phrase with a left-to-right color sweep when its paragraph enters view.
```html
<p data-se-highlight>Read this <mark>key phrase appears</mark> and continue reading.</p>
```
`mark` transitions `background-size: 0% → 100%` when its parent receives `.is-in`. Use semantic `<mark>`, not a generic span.

#### 4. Sticky shrinking navigation — `[data-se-nav]`
Shrink the header while scrolling down and expand it again near the top.
```html
<header data-se-nav class="site-nav">…</header>
```
A single rAF-throttled scroll listener toggles `.is-shrunk` when `scrollY > 24`. Change padding/font-size through a class; do not set inline styles every frame.

#### 5. Back to top — `[data-se-top]`
Show a back-to-top button only after scrolling past one viewport.
```html
<button data-se-top aria-label="Back to top">↑</button>
```
On click, call `window.scrollTo({ top: 0, behavior: "smooth" })` (use `"auto"` when `prefers-reduced-motion` applies). Show it when `scrollY > innerHeight`.

#### 6. Scrollspy TOC — `[data-se-toc] a[href^="#"]` + `section[id]`
A sticky table of contents highlights the link for the section being read.
```html
<nav data-se-toc><a href="#s1">Section 1</a><a href="#s2">Section 2</a></nav>
<section id="s1">…</section><section id="s2">…</section>
```
`IntersectionObserver` with `rootMargin: "-40% 0px -55% 0px"` adds `.is-active` to the matching link. Gallery #19 (Auto-Generated Anchor TOC) is a reference for the idea only; write your own code.

#### 7. Light parallax — `[data-se-parallax="0.2"]`
Move content slower or faster than the scroll to create depth.
```html
<div data-se-parallax="0.15">Moves slowly to create depth</div>
```
An rAF loop sets `translateY = (elCenter - viewportCenter) * speed`. Recommended `|v| ≤ 0.3`; higher values can cause motion sickness. Do NOT use for small text that must remain easy to read.

## Origin
- The user approved "làm đi hỏi nhiều quá" ("just do it, too many questions"). Instead of bulk-copying 81 works, this skill provides seven generic patterns using standard techniques (IntersectionObserver, scroll listener, rAF), not anyone's distinctive creative expression, so downstream users can refer to working examples, as with `blur` and `timeline`.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
