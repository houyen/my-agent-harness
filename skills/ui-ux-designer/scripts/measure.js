// Run in the page (browser eval). Reports what the first screen holds and where each block starts.
// Optional: set window.__uxMain to a CSS selector for the screen's main content before running.
(() => {
  const CONTROLS = 'button,a[href],input,select,textarea,summary,[role=button],[role=tab]';
  const visible = (e) => {
    const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden';
  };
  const top = (e) => Math.round(e.getBoundingClientRect().top + window.scrollY);
  const all = [...document.querySelectorAll(CONTROLS)].filter(visible);
  const first = all.filter((e) => {
    const r = e.getBoundingClientRect();
    return r.top < window.innerHeight && r.bottom > 0;
  });
  const blocks = [];
  const walk = (el, depth) => {
    const children = [...el.children].filter(visible);
    // A lone wrapper is not a block: look through it without spending depth.
    if (children.length === 1 && children[0].children.length > 0) return walk(children[0], depth);
    for (const c of children) {
      const h = Math.round(c.getBoundingClientRect().height);
      if (h < 24) continue;
      blocks.push({
        depth,
        tag: c.tagName.toLowerCase(),
        class: String(c.getAttribute('class') ?? '').split(/\s+/).slice(0, 2).join('.'),
        y: top(c),
        h,
        controls: [...c.querySelectorAll(CONTROLS)].filter(visible).length,
        text: (c.innerText ?? '').replace(/\s+/g, ' ').slice(0, 40),
      });
      if (depth < 3 && h > 160) walk(c, depth + 1);
    }
  };
  walk(document.body, 0);
  const main = window.__uxMain ? document.querySelector(window.__uxMain) : null;
  return JSON.stringify({
    viewport: [window.innerWidth, window.innerHeight],
    pageHeight: document.documentElement.scrollHeight,
    controlsTotal: all.length,
    controlsFirstScreen: first.length,
    mainTop: main ? top(main) : null,
    blocks: blocks.slice(0, 80),
  });
})();
