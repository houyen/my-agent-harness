// Run in the page (browser eval). Read-only. Every hit is a lead to confirm on a screenshot.
// Optional: set window.__uxScope to a CSS selector (an open dialog, one panel) to check only that part.
(() => {
  const LIMIT = 15;
  const scope = window.__uxScope ? document.querySelector(window.__uxScope) : document.body;
  if (!scope) return JSON.stringify({ error: `__uxScope matches nothing: ${window.__uxScope}` });
  const all = [...scope.querySelectorAll('*')];
  const visible = (e) => {
    const r = e.getBoundingClientRect();
    // checkVisibility also rejects opacity 0 on any ancestor (hidden-checkbox toggles).
    return r.width > 1 && r.height > 1 && r.right > 0 && r.bottom + window.scrollY > 0
      && e.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  };
  const shown = all.filter(visible);
  const name = (e) => {
    const cls = String(e.getAttribute('class') ?? '').trim().split(/\s+/).filter(Boolean).slice(0, 2);
    const text = (e.innerText ?? e.value ?? '').replace(/\s+/g, ' ').trim().slice(0, 30);
    return `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${cls.length ? '.' + cls.join('.') : ''}${text ? ` "${text}"` : ''}`;
  };
  const sample = (list) => ({ count: list.length, sample: list.slice(0, LIMIT) });
  const hasText = (e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
  const textEls = shown.filter(hasText);

  // Any CSS color (rgb, oklch, color()) to [r, g, b, a] by painting one pixel.
  const ctx = Object.assign(document.createElement('canvas'), { width: 1, height: 1 })
    .getContext('2d', { willReadFrequently: true });
  const rgba = (color) => {
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  };
  const over = (top, bottom) => [0, 1, 2].map((i) => top[i] * top[3] + bottom[i] * (1 - top[3]));
  const background = (el) => {
    const layers = [];
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.backgroundImage !== 'none' || Number(s.opacity) < 1) return null;
      const c = rgba(s.backgroundColor);
      if (c[3] > 0) layers.push(c);
      if (c[3] === 1) break;
    }
    return layers.reverse().reduce((base, layer) => over(layer, base), [255, 255, 255]);
  };
  const luminance = (c) => {
    const [r, g, b] = c.map((v) => {
      const x = v / 255;
      return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };

  const sizes = {};
  const tight = [];
  const lowContrast = [];
  let unknownContrast = 0;
  const fonts = {};
  for (const e of textEls) {
    const s = getComputedStyle(e);
    const size = parseFloat(s.fontSize);
    sizes[size] = (sizes[size] ?? 0) + 1;
    fonts[s.fontFamily] = (fonts[s.fontFamily] ?? 0) + 1;
    const lh = parseFloat(s.lineHeight); // NaN for "normal"
    if (lh / size < 1.1) tight.push(`${(lh / size).toFixed(2)} ${name(e)}`);
    const bg = background(e);
    if (!bg) { unknownContrast++; continue; }
    const fg = over(rgba(s.color), bg);
    const [hi, lo] = [luminance(fg), luminance(bg)].sort((a, b) => b - a);
    const ratio = (hi + 0.05) / (lo + 0.05);
    const large = size >= 24 || (size >= 18.66 && Number(s.fontWeight) >= 700);
    if (ratio < (large ? 3 : 4.5) && !e.closest(':disabled,[aria-disabled=true]')) {
      lowContrast.push(`${ratio.toFixed(2)} ${name(e)}`);
    }
  }

  // Characters on the first rendered line of wrapped running text.
  const longLines = [];
  for (const e of textEls) {
    if (e.closest('pre,code,table') || (e.innerText ?? '').trim().length < 90) continue;
    const range = document.createRange();
    const walker = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
    let top = null;
    let count = 0;
    let wrapped = false;
    for (let n = walker.nextNode(); n && !wrapped; n = walker.nextNode()) {
      for (let i = 0; i < n.length; i++) {
        range.setStart(n, i);
        range.setEnd(n, i + 1);
        const r = range.getBoundingClientRect();
        if (!r.width || !r.height) continue;
        top ??= r.top;
        if (r.top > top + r.height * 0.8) { wrapped = true; break; }
        count++;
      }
    }
    if (wrapped && count > 90) longLines.push(`${count} ${name(e)}`);
  }

  const transitionAll = shown.filter((e) => {
    const s = getComputedStyle(e);
    const props = s.transitionProperty.split(', ');
    const times = s.transitionDuration.split(', ');
    return props.some((p, i) => p === 'all' && parseFloat(times[i % times.length]) > 0);
  }).map(name);

  const boxed = (e) => {
    // A framed code block inside a panel is content, not a card.
    if (e.matches('button,input,select,textarea,a,label,td,th,pre,code')) return false;
    const r = e.getBoundingClientRect();
    if (r.width < 120 || r.height < 60) return false;
    const s = getComputedStyle(e);
    const framed = ['Top', 'Right', 'Bottom', 'Left']
      .every((side) => parseFloat(s[`border${side}Width`]) > 0 && s[`border${side}Style`] !== 'none');
    return framed || s.boxShadow !== 'none';
  };
  const boxes = shown.filter(boxed);
  const nested = boxes.filter((e) => boxes.some((o) => o !== e && o.contains(e))).map(name);

  const controls = shown.filter((e) => e.matches('button,a[href],input:not([type=hidden]),select,textarea,summary,[role=button],[role=tab]'));
  const inProse = (e) => e.tagName === 'A' && getComputedStyle(e).display === 'inline'
    && [...e.parentElement.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
  const targets = (min) => controls.filter((e) => {
    const r = e.getBoundingClientRect();
    return !inProse(e) && Math.min(r.width, r.height) < min;
  }).map((e) => {
    const r = e.getBoundingClientRect();
    return `${Math.round(r.width)}x${Math.round(r.height)} ${name(e)}`;
  });

  // Neighbours in one row whose boxes almost touch or overlap.
  const crowded = [];
  for (const e of controls) {
    const next = e.nextElementSibling ?? e.parentElement.nextElementSibling;
    const other = next && (controls.includes(next) ? next : controls.find((c) => next.contains(c)));
    if (!other || inProse(e)) continue;
    const a = e.getBoundingClientRect();
    const b = other.getBoundingClientRect();
    const sameRow = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > Math.min(a.height, b.height) / 2;
    const gap = Math.round(b.left - a.right);
    // Joined segments (tabs, toggles) share an edge on purpose: same tag, same class.
    const joined = e.tagName === other.tagName && e.classList[0] === other.classList[0];
    if (sameRow && b.left > a.left && gap < 4 && !joined) crowded.push(`${gap}px ${name(e)} | ${name(other)}`);
  }

  // Controls a screen reader announces without a name. A placeholder is a hint, not a name.
  const spoken = (e) => {
    const ids = (e.getAttribute('aria-labelledby') ?? '').split(/\s+/).filter(Boolean);
    const parts = [
      e.getAttribute('aria-label'), e.getAttribute('title'), e.getAttribute('alt'),
      ...ids.map((id) => document.getElementById(id)?.textContent),
      ...[...(e.labels ?? [])].map((l) => l.textContent),
      e.matches('input,select,textarea') ? null : e.textContent,
      e.matches('input[type=submit],input[type=reset],input[type=button]') ? e.value || e.type : null,
      ...[...e.querySelectorAll('img[alt],[aria-label]')].map((n) => n.getAttribute('alt') ?? n.getAttribute('aria-label')),
    ];
    return parts.some((t) => t?.trim());
  };
  const missingNames = controls.filter((e) => !spoken(e)).map(name);

  // Two controls covering each other. A few pixels already steal clicks, so no share-of-area threshold.
  const controlOverlaps = [];
  controls.forEach((a, i) => controls.slice(i + 1).forEach((b) => {
    if (a.contains(b) || b.contains(a)) return;
    const p = a.getBoundingClientRect();
    const q = b.getBoundingClientRect();
    const w = Math.min(p.right, q.right) - Math.max(p.left, q.left);
    const h = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top);
    if (w >= 4 && h >= 4) controlOverlaps.push(`${Math.round(w)}x${Math.round(h)}px ${name(a)} | ${name(b)}`);
  }));

  // Buttons and fields side by side in one parent with different heights.
  const unevenRows = [];
  const rowControls = controls.filter((e) => e.matches('button,select,[role=button],input:not([type=checkbox],[type=radio],[type=range],[type=color])'));
  for (const parent of new Set(rowControls.map((e) => e.parentElement))) {
    const row = rowControls.filter((e) => e.parentElement === parent);
    for (let i = 1; i < row.length; i++) {
      const p = row[i - 1].getBoundingClientRect();
      const q = row[i].getBoundingClientRect();
      const sameRow = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top) > Math.min(p.height, q.height) / 2;
      if (sameRow && Math.abs(p.height - q.height) > 3) {
        unevenRows.push(`${Math.round(p.height)}px ${name(row[i - 1])} | ${Math.round(q.height)}px ${name(row[i])}`);
      }
    }
  }

  // Submit buttons not fully inside the first screen. Meaningful with the page scrolled to the top.
  const submitsPastFold = controls
    .filter((e) => e.matches('form button:not([type=button]):not([type=reset]),form input[type=submit]'))
    .map((e) => ({ e, bottom: Math.round(e.getBoundingClientRect().bottom + window.scrollY) }))
    .filter(({ bottom }) => bottom > window.innerHeight)
    .map(({ e, bottom }) => `bottom ${bottom} of ${window.innerHeight} ${name(e)}`);

  const browserDefaults = [];
  for (const e of controls) {
    const s = getComputedStyle(e);
    if (e.tagName === 'A' && ['rgb(0, 0, 238)', 'rgb(85, 26, 139)'].includes(s.color)) {
      browserDefaults.push(`link color ${name(e)}`);
    }
    if (e.matches('input[type=checkbox],input[type=radio]') && s.appearance !== 'none' && s.accentColor === 'auto') {
      browserDefaults.push(`native ${e.type} ${name(e)}`);
    }
  }

  const links = {};
  for (const a of controls.filter((e) => e.tagName === 'A')) {
    (links[a.href] ??= []).push(name(a));
  }

  // The same running text shown twice: equal, or one block quoting another whole.
  const flat = (e) => (e.innerText ?? '').replace(/\s+/g, ' ').trim();
  const passages = textEls
    .filter((e) => !e.closest('svg,script,style,pre,code') && getComputedStyle(e).display !== 'inline')
    .map((e) => ({ e, text: flat(e) }))
    .filter(({ text }) => text.length >= 40);
  const repeated = [];
  passages.forEach((a, i) => {
    const earlier = passages.slice(0, i).filter((b) => !b.e.contains(a.e) && !a.e.contains(b.e));
    const twin = earlier.find((b) => b.text === a.text)
      ?? earlier.find((b) => b.text.includes(a.text) || a.text.includes(b.text));
    if (twin) repeated.push(`${name(twin.e)} | ${name(a.e)}`);
  });

  // Text cut by a line clamp, an ellipsis or a fixed height, with no control beside it to open the rest.
  const clipped = textEls.filter((e) => {
    const s = getComputedStyle(e);
    const cuts = (e.scrollHeight > e.clientHeight + 2 && ['hidden', 'clip'].includes(s.overflowY))
      || (e.scrollWidth > e.clientWidth + 2 && ['hidden', 'clip'].includes(s.overflowX));
    if (!cuts || e.clientWidth < 8 || e.closest('a[href],button,summary')) return false;
    const opener = (e.id && document.querySelector(`[aria-controls~="${CSS.escape(e.id)}"]`))
      || [e.previousElementSibling, e.nextElementSibling, e.nextElementSibling?.nextElementSibling]
        .map((n) => (n?.matches('[aria-expanded]') ? n : n?.querySelector('[aria-expanded]'))).find(Boolean);
    return !(opener && visible(opener));
  }).map(name);

  // Nodes and labels of an inline SVG that cover each other. Lines are not compared.
  const overlaps = [];
  for (const svg of shown.filter((e) => e.matches('svg'))) {
    const nodes = [...svg.querySelectorAll('a,[role=button],[tabindex]')].filter(visible);
    const labels = [...svg.querySelectorAll('text')].filter((t) => visible(t) && !nodes.some((n) => n.contains(t)));
    const items = [...nodes, ...labels].map((e) => ({ e, r: e.getBoundingClientRect() }));
    items.forEach((a, i) => items.slice(i + 1).forEach((b) => {
      const w = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
      const h = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
      const label = (e) => e.textContent.replace(/\s+/g, ' ').trim().slice(0, 30);
      if (w > 1 && h > 1 && !a.e.contains(b.e) && !b.e.contains(a.e)) {
        overlaps.push(`${Math.round(w)}x${Math.round(h)}px "${label(a.e)}" | "${label(b.e)}"`);
      }
    }));
  }

  // Content hidden behind an inner horizontal scrollbar; code blocks scroll by design.
  const scrollers = shown.filter((e) => !e.matches('html,body,pre,code,input,textarea')
    && ['auto', 'scroll'].includes(getComputedStyle(e).overflowX)
    && e.scrollWidth > e.clientWidth + 1)
    .map((e) => `${e.scrollWidth - e.clientWidth}px ${name(e)}`);

  const width = document.documentElement.clientWidth;
  const scrollWidth = document.documentElement.scrollWidth;
  return JSON.stringify({
    url: location.href,
    scope: window.__uxScope ?? 'body',
    viewport: [window.innerWidth, window.innerHeight],
    title: document.title,
    overflowX: {
      px: Math.max(0, scrollWidth - width),
      past: scrollWidth > width
        ? sample(shown.filter((e) => e.getBoundingClientRect().right > width + 1).map(name))
        : sample([]),
      scrollers: sample(scrollers),
    },
    fontSizes: sizes,
    tightLineHeight: sample(tight),
    longLines: sample(longLines),
    crowdedControls: sample(crowded),
    missingNames: sample(missingNames),
    controlOverlaps: sample(controlOverlaps),
    unevenRows: sample(unevenRows),
    submitsPastFold: sample(submitsPastFold),
    transitionAll: sample(transitionAll),
    nestedBoxes: sample(nested),
    targetsUnder24: sample(targets(24)),
    targetsUnder44: targets(44).length,
    lowContrast: sample(lowContrast),
    unknownContrast,
    browserDefaults: sample(browserDefaults),
    fontStacks: fonts,
    repeatedText: sample(repeated),
    clippedText: sample(clipped),
    svgOverlaps: sample(overlaps),
    duplicateLinks: sample(Object.entries(links).filter(([, v]) => v.length > 1).map(([href, v]) => `${v.length}x ${href}`)),
  });
})();
