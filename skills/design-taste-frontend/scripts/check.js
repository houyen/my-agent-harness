// Run in the page (browser eval). Read-only. Every hit is a lead to confirm on a screenshot.
(() => {
  const LIMIT = 15;
  const all = [...document.body.querySelectorAll('*')];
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

  // Content hidden behind an inner horizontal scrollbar; code blocks scroll by design.
  const scrollers = shown.filter((e) => !e.matches('html,body,pre,code,input,textarea')
    && ['auto', 'scroll'].includes(getComputedStyle(e).overflowX)
    && e.scrollWidth > e.clientWidth + 1)
    .map((e) => `${e.scrollWidth - e.clientWidth}px ${name(e)}`);

  const width = document.documentElement.clientWidth;
  const scrollWidth = document.documentElement.scrollWidth;
  return JSON.stringify({
    url: location.href,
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
    transitionAll: sample(transitionAll),
    nestedBoxes: sample(nested),
    targetsUnder24: sample(targets(24)),
    targetsUnder44: targets(44).length,
    lowContrast: sample(lowContrast),
    unknownContrast,
    browserDefaults: sample(browserDefaults),
    fontStacks: fonts,
    duplicateLinks: sample(Object.entries(links).filter(([, v]) => v.length > 1).map(([href, v]) => `${v.length}x ${href}`)),
  });
})();
