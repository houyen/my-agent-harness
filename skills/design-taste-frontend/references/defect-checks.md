# Defect checks

Faults a user can hit, as opposed to taste. Run them on the rendered page, on every screen in scope.

## Content

| Check | How |
|---|---|
| Copy points to a tab, button, page or feature that is gone or renamed | Collect every in-UI mention of another place ("open the X tab", "press Y") and find each target by its current label. Search the source too: help text, empty states, error messages |
| Product name differs between places | Compare header, footer, copyright line, `<title>`, meta tags and app manifest |
| The same fact appears several times on one screen | Read the screenshot top to bottom and list repeats |

## Actions

| Check | How |
|---|---|
| Two buttons or links lead to the same destination on one screen | `duplicateLinks` from the script; compare button handlers by hand |
| A filled button in the global header competes with the screen's own primary action | Count filled buttons in the first viewport |
| On a tool page the main content starts below the fold | Run `../../ui-ux-designer/scripts/measure.js` with `window.__uxMain` set; compare `mainTop` with the viewport height |

## Rendering

| Check | How |
|---|---|
| Browser default styles left over: blue or purple links, native checkbox and radio, default focus ring | `browserDefaults` from the script, then tab through the page and look |
| Contrast or type breaks in one theme | Repeat the script and the captures in every theme, not only the default |
| Empty, error and loading states missing or unstyled | Trigger each one (no data, bad input, slow or failed request). Not triggered means not checked |
| Stacked diacritics clipped or mismatched | Check `line-height`, fallback fonts (a theme using `system-ui` renders differently per OS), uppercase transforms, and look at real screenshots with accented text |

## Script

Evaluate [../scripts/check.js](../scripts/check.js) in the page with the browser tool's eval. It returns JSON: horizontal overflow of the page and of inner scroll areas (`overflowX.scrollers`), font-size spread, tight line-height, `transition: all`, boxes inside boxes, small touch targets, low contrast, browser defaults, font stacks, duplicate link targets.

Limits:

- Every hit is a lead. Confirm it on a screenshot before reporting it.
- It reads the current state only: closed menus, other themes, other routes and hover or focus styles need their own run or a manual check.
- Focus visibility cannot be measured when the tab does not have focus.
- Narrow widths measured in an iframe or a resized window do not emulate touch or a mobile user agent.
- `overflowX.scrollers` skips code blocks. A table that scrolls sideways may be intended: check that no needed column is hidden without a hint.
- Contrast over images, gradients or translucent ancestors is counted as `unknown`, not as a pass.
- Shadow roots and cross-origin frames are not inspected.
- Touch targets: the 24 px list ignores the spacing exception of WCAG 2.5.8, so short text links in lists show up. The 44 px count is a comfort guideline, not a failure.
