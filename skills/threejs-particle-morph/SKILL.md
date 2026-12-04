---
name: threejs-particle-morph
description: Morph Three.js particles (THREE.Points + BufferGeometry) from random positions into an image or logo as the page scrolls, using pixels sampled from a hidden canvas as target coordinates. Trigger phrases include "particle image", "hạt hội tụ thành logo", "three.js particle scroll", "particle morph", or /threejs-particle-morph.
---

# threejs-particle-morph — morph particles into an image

## Steps

1. **Sample target coordinates from the image:** draw it to a small canvas (about 160 px on its longest side), read `getImageData`, and keep pixels with sufficient alpha and brightness. Each pixel gives a target position `(x, y, 0)` and a color.
2. **Starting positions:** distribute particles randomly in a large volume around the scene.
3. **Each frame:** interpolate `pos = lerp(start, target, easeOut(progress))`; derive `progress` from the containing canvas's scroll position.

```js
function sample(img, W = 160, threshold = 40) {
  const c = document.createElement('canvas');
  const s = W / Math.max(img.width, img.height);
  c.width = Math.round(img.width * s); c.height = Math.round(img.height * s);
  const ctx = c.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(img, 0, 0, c.width, c.height);
  const { data } = ctx.getImageData(0, 0, c.width, c.height);
  const pts = [], cols = [];
  for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) {
    const i = (y * c.width + x) * 4;
    if (data[i + 3] > 128 && (data[i] + data[i + 1] + data[i + 2]) / 3 > threshold) {
      pts.push((x - c.width / 2) / 20, (c.height / 2 - y) / 20, 0);
      cols.push(data[i] / 255, data[i + 1] / 255, data[i + 2] / 255);
    }
  }
  return { pts: new Float32Array(pts), cols: new Float32Array(cols) };
}

const { pts: target, cols } = sample(img);
const n = target.length / 3;
const start = Float32Array.from({ length: n * 3 }, () => (Math.random() - 0.5) * 30);
const pos = start.slice();
const geo = new THREE.BufferGeometry();
geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
geo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
const points = new THREE.Points(geo, new THREE.PointsMaterial({ size: 0.08, vertexColors: true, sizeAttenuation: true }));
scene.add(points);

const ease = (t) => 1 - Math.pow(1 - t, 3);
function update(p) {
  const e = ease(p);
  for (let i = 0; i < pos.length; i++) pos[i] = start[i] + (target[i] - start[i]) * e;
  geo.attributes.position.needsUpdate = true;
}
```

## Rules

- Use same-origin images or CORS-enabled sources so `getImageData` is not blocked by a tainted canvas.
- Keep particle count around 30,000 or fewer; lower `W` on phones.
- For many particles, move the lerp to a vertex shader with `uniform float uProgress` instead of updating the array on the CPU.
- With reduced motion, show the final target immediately.
- Dispose of `geometry`, `material`, and `renderer` when removing the component.

## Pitfalls

- Canvas Y points down while Three.js Y points up; `sample` flips the axis.
- Transparent-background logos give the cleanest results; photographed images may need a tuned brightness threshold.

## Next step

Use `/playwright-verify`: capture at progress 0, 0.5, and 1, and check the visible particle count.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
