---
name: blur
description: Create full-screen image transitions with a WebGL “zoom blur” (Three.js + custom fragment shader, with pointer parallax). Use for a hero or slideshow. Trigger phrases include "hiệu ứng blur ảnh", "chuyển ảnh zoom blur", "hero WebGL", "slideshow shader", or /blur. GPU intensive; for ordinary scroll effects, use `scroll-effects`.
---

# blur — full-screen zoom blur transitions (WebGL)

An independent rewrite for this repository. There are no accompanying assets; the code below contains the complete technique.

## When to use

- Full-screen image hero or slideshow with 3–8 images, intended for viewers on larger screens.
- Avoid it on already-heavy pages, low-powered devices, or for lightweight scroll effects; use `scroll-effects` instead.

## Mechanism

1. A `PlaneGeometry(2, 2)` fills clip space. Its `ShaderMaterial` has two textures, `uFrom` and `uTo`, and a progress value `uProgress` from 0 to 1.
2. The fragment shader samples each texture repeatedly along the vector from the image center to the pixel (radial blur). Blur peaks midway (`sin(pi * p)`) while the image blends from `uFrom` to `uTo`.
3. The pointer shifts the blur center and UV slightly (parallax); interpolate smoothly with lerp each frame.

```glsl
uniform sampler2D uFrom, uTo;
uniform float uProgress;      // 0..1
uniform vec2 uMouse;          // -0.5..0.5
varying vec2 vUv;
const int TAPS = 12;

vec4 radial(sampler2D t, vec2 uv, vec2 c, float amt) {
  vec4 sum = vec4(0.0);
  for (int i = 0; i < TAPS; i++) {
    float k = float(i) / float(TAPS - 1);
    sum += texture2D(t, uv + (c - uv) * k * amt);
  }
  return sum / float(TAPS);
}

void main() {
  vec2 c = vec2(0.5) + uMouse * 0.1;
  float amt = sin(3.14159265 * uProgress) * 0.35;
  vec2 uv = vUv + uMouse * 0.02;
  gl_FragColor = mix(radial(uFrom, uv, c, amt), radial(uTo, uv, c, amt), smoothstep(0.0, 1.0, uProgress));
}
```

```js
const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
// tween uProgress with gsap.to(material.uniforms.uProgress, { value: 1, duration: 1.2, ease: 'power2.inOut' })
```

## Rules

- For `prefers-reduced-motion: reduce`, switch images with a CSS crossfade and do not initialize WebGL.
- Set texture `colorSpace = SRGBColorSpace`. Power-of-two dimensions are optional; set `generateMipmaps = false` when `minFilter = LinearFilter`.
- Render only during transitions or pointer movement; stop `requestAnimationFrame` while idle.
- Dispose of `texture`, `material`, and `renderer` when removing the component.
- Include a fallback `<img>` in the HTML for browsers without WebGL.

## Pitfalls

- For images with different aspect ratios, calculate a “cover”-style `uvScale`; do not stretch them.
- The `TAPS` loop must use a compile-time constant (GLSL ES 1.0).
- Safari on iOS limits canvas size; set `setPixelRatio(1.5)` if frames stutter.

## Next step

Use `/playwright-verify`: capture progress 0, 0.5, and 1, and measure the lowest FPS.
## Output language

Use an explicitly requested output language; otherwise follow the conversation language. If no preference is clear, use English.
