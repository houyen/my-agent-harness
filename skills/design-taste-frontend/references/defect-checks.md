# Defect checks

Faults a user can hit, as opposed to taste. Run them on the rendered page, on every screen in scope.

## Content

| Check | How |
|---|---|
| Copy points to a tab, button, page or feature that is gone or renamed | Collect every in-UI mention of another place ("open the X tab", "press Y") and find each target by its current label. Search the source too: help text, empty states, error messages |
| Product name differs between places | Compare header, footer, copyright line, `<title>`, meta tags and app manifest |
| The same fact appears several times on one screen | `repeatedText` from the script, then read the screenshot top to bottom and list repeats: a summary, a side panel and a lead sentence often restate the same values in other words, which the script cannot see. On a page built from data, run it on the records with the most and the most similar content |
| Text is cut off with no way to read the rest | `clippedText` from the script. Give the block a control that opens it, or let it wrap |
| Nodes or labels of a diagram cover each other | `svgOverlaps` from the script, with the most nodes the data can produce |
| Running text is too wide to read | `longLines` from the script (over 90 characters on a line). Aim for 55–75; cap the text, not its panel |
| A button or link label makes no sense read alone | List the labels without their surroundings. Each names an action and its object, and does what it says |

## Actions

| Check | How |
|---|---|
| Two buttons or links lead to the same destination on one screen | `duplicateLinks` from the script; compare button handlers by hand. A fault when both compete for the same decision. Fine when each serves its own way of reading: a node on a map and its row in the list, a citation in the text and its entry under sources |
| A filled button in the global header competes with the screen's own primary action | Count filled buttons in the first viewport |
| On a tool page the main content starts below the fold | Run `../../ui-ux-designer/scripts/measure.js` with `window.__uxMain` set; compare `mainTop` with the viewport height |
| A short form hides its submit button below the first screen on a phone | `submitsPastFold` from the script at the top of the page. First fold away fields that are optional or prefilled |
| Controls in the header or a toolbar touch each other | `crowdedControls` from the script |
| Two controls cover each other, so a click lands on the wrong one | `controlOverlaps` from the script |
| Buttons and fields in one row differ in height | `unevenRows` from the script |
| An icon button or a field has no name for a screen reader | `missingNames` from the script |

## Rendering

| Check | How |
|---|---|
| Browser default styles left over: blue or purple links, native checkbox and radio, default focus ring | `browserDefaults` from the script, then tab through the page and look |
| Contrast or type breaks in one theme | Repeat the script and the captures in every theme, not only the default |
| The shared header changes shape between routes | At each viewport, compare header height, number of rows and brand wrapping on every route. One header needs one layout |
| Empty, error and loading states missing or unstyled | Trigger each one (no data, bad input, slow or failed request). Not triggered means not checked |
| Stacked diacritics clipped or mismatched | Check `line-height`, fallback fonts (a theme using `system-ui` renders differently per OS), uppercase transforms, and look at real screenshots with accented text |

## States and edge data

Trigger these where the screen has data, a form or a save. What you did not trigger is not checked.

| Check | How |
|---|---|
| Pending, stale, unavailable and zero look the same | Cause each one. A failed load must not read as "0" or "none", and old data says it is old |
| Refresh blanks the work on screen | Reload the data: the previous result stays visible until the new one arrives |
| A rejected save loses what the user typed | Make the save fail: the draft stays, the message names the item and the smallest fix |
| A second fast click writes twice | Double-click the action with a slow response |
| Submitting an invalid form leaves the user searching | Focus moves to the first invalid field, and each error sits beside its field |
| Closing a dialog drops the user's place | Focus returns to the control that opened it, or to its nearest valid neighbour |
| Layout holds only for tidy data | Try a very long name, an empty result, one item, and the last item in a filter |
| Totals and rates disagree with the filtered rows | Recompute from the visible rows; round once, at the end |

Never trigger a save, payment or delete against production data. Use a local or test instance.

## Script

Evaluate [../scripts/check.js](../scripts/check.js) in the page with the browser tool's eval. It returns JSON: horizontal overflow of the page and of inner scroll areas (`overflowX.scrollers`), font-size spread, tight line-height, `transition: all`, boxes inside boxes, small touch targets, low contrast, browser defaults, font stacks, duplicate link targets, repeated passages, text cut without a control, overlapping SVG nodes, long text lines, crowded controls, controls covering each other, uneven control rows, controls without a name, submit buttons past the first screen.

With a dialog open, set `window.__uxScope` to its selector first. Otherwise the page behind it is measured too and its hits land in the dialog's results. Clear it afterwards.

Limits:

- Every hit is a lead. Confirm it on a screenshot before reporting it.
- It reads the current state only: closed menus, other themes, other routes and hover or focus styles need their own run or a manual check.
- Wait for transitions to end before running it. Colors and boxes read in mid-transition give false hits: repeat a surprising result once before reporting it.
- `crowdedControls` compares neighbours only and skips joined segments that share a tag and first class.
- `controlOverlaps` also hits controls under a sticky or floating bar and controls scrolled out of a clipped area. Run it at the top of the page.
- Focus styles and focus events do not work while `document.hasFocus()` is `false`. Click an empty spot in the page with the browser tool, check the value again, then measure.
- `repeatedText` compares blocks of 40 characters or more that are on screen now. Open the closed parts and run it again. A block that quotes this page on purpose is also a hit: keep it when the quote tells the reader something the first place does not.
- Narrow widths measured in an iframe or a resized window do not emulate touch or a mobile user agent.
- `overflowX.scrollers` skips code blocks. A table that scrolls sideways may be intended: check that no needed column is hidden without a hint.
- Contrast over images, gradients or translucent ancestors is counted as `unknown`, not as a pass.
- Shadow roots and cross-origin frames are not inspected.
- Touch targets: the 24 px list ignores the spacing exception of WCAG 2.5.8, so short text links in lists show up. The 44 px count is a comfort guideline, not a failure.
