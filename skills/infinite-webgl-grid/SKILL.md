---
name: infinite-webgl-grid
description: Create an infinite WebGL image grid (Three.js) in any direction by drag or scroll using coordinate wrapping (modulo), with only N×N real tiles. Trigger phrases include "lưới ảnh vô hạn", "infinite grid", "kéo ảnh WebGL", "gallery vô hạn", or /infinite-webgl-grid.
---

# infinite-webgl-grid — infinite grid with modulo wrapping

## Idea

Do not create an infinite number of meshes. Create an N×N grid (for example, 5×5) with total width `W`. Maintain a virtual offset `(ox, oy)` accumulated from drag or wheel input. Each frame, recompute tile `(i, j)` positions and wrap them with modulo around the camera, making the grid appear infinite.

## Core

```js
const N = 5, TILE = 2, GAP = 0.2, STEP = TILE + GAP, SPAN = N * STEP;
const wrap = (v, span) => ((v % span) + span) % span;       // modulo is always positive

function layout(offset) {
  tiles.forEach(({ mesh, i, j }) => {
    const x = wrap(i * STEP + offset.x + SPAN / 2, SPAN) - SPAN / 2;
    const y = wrap(j * STEP + offset.y + SPAN / 2, SPAN) - SPAN / 2;
    mesh.position.set(x, y, 0);
  });
}
```

```js
// Drag: accumulate world-unit deltas and add inertia.
const vel = new THREE.Vector2(), offset = new THREE.Vector2();
addEventListener('pointermove', (e) => { if (!dragging) return; vel.set(e.movementX, -e.movementY).multiplyScalar(unitsPerPx); });
function tick() { offset.add(vel); vel.multiplyScalar(0.92); layout(offset); renderer.render(scene, cam); requestAnimationFrame(tick); }
```

## Rules

- Make `SPAN` at least one tile larger than the camera's visible area, or gaps will appear at the edges.
- Load each texture once and reuse it across tiles with `(i + j * N) % imageCount`.
- Share one `PlaneGeometry` across tiles, with a separate `MeshBasicMaterial` per texture (or use `InstancedMesh` for large N).
- To enable wheel input, add to `vel` (using `preventDefault` and `{ passive: false }`).
- For `prefers-reduced-motion`, remove inertia and use short discrete steps.
- Dispose of geometry, material, texture, and renderer when removing the component.

## Pitfalls

- JS `%` can return a negative value; use the `wrap` helper above.
- High pixel ratios are costly; cap with `Math.min(devicePixelRatio, 2)`.
- For touch devices, set `touch-action: none` on the canvas.
- For clickable details on tiles, use a `Raycaster` with the wrapped positions.

## Next step

Use `/playwright-verify`: drag a long distance in all four directions and confirm there are no gaps.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
