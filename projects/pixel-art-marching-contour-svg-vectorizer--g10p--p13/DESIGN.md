# DESIGN.md — Pixel-Art Contour SVG Vectorizer (`--g10p--p13`)

## 1. Baseline Audit & Defects
- **Original UI**: Hardcoded single heart sprite dumped into `#out` on `#0f172a` with zero pixel editing, zero sprite presets, no contour/vertex stats, and no SVG download.
- **Core Preservation Contract**: Must import and call `pixelGridToSvg` and `traceColorContours` from `src/pixel_vectorizer.js` verbatim so `tests/test_pixel_vectorizer.mjs` passes.

## 2. Three Contrasting Design Directions
1. **Neutral Matte-Gray Sprite Foundry (Selected)**: Neutral studio matte gray (`#e7e9ec` ground, `#ffffff` clean bench, `#18181b` ink, `#0d9488` teal accent) so sprite colors remain color-accurate without tint distortion.
2. **Retro CRT Arcade**: Scanlines and neon purple. Distorts exact vector contour clarity.
3. **Dark IDE Panel**: Navy background that reduces contrast for dark sprite outlines.

## 3. Design System Tokens
- **Palette**: Studio Gray `#e7e9ec`, Bench White `#ffffff`, Hairline `#cfd4dc`, Ink `#18181b`, Muted `#52525b`, Teal Accent `#0f766e`.
- **Typography**: Clean geometric sans + `ui-monospace` (`tabular-nums`) for contour count & simplified vertex count.
- **Layout**: `1440px` side-by-side paintable pixel editor and live vectorized SVG preview; `390px` stacked layout.
