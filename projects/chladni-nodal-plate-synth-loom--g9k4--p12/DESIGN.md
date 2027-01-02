# DESIGN.md — Chladni Nodal Plate Synth Loom (`--g9k4--p12`)

## 1. Baseline Audit & Defects
- **Original UI**: 9-line `index.html` rendering a single hardcoded static SVG (`n=3, m=5`) on flat `#0b1020` with zero controls, zero frequency/mode feedback, zero presets, and no SVG export.
- **Core Preservation Contract**: Must import and use `src/chladni_math.js` (`chladniField`, `extractNodalSegments`, `renderChladniSVG`) verbatim without breaking `tests/test_chladni.mjs`.

## 2. Three Contrasting Design Directions
1. **19th-Century Acoustic Brass & Slate Laboratory (Selected)**: Deep acoustic slate (`#131517`), brushed brass nodal contours (`#d4a656`), warm ivory serif display (`Georgia`), and precision instrument-dial sliders with subtle sand-grain accumulation along zero-crossings. Grounded directly in Ernst Chladni's 1787 brass-plate acoustic experiments.
2. **High-Key Paper Acoustic Blueprint**: Off-white archival rag paper with Prussian blue ink contours and hairline dimension ticks. Clean, but loses the physical contrast of bright sand grains settling on a dark vibrating plate.
3. **Phosphor CRT Oscilloscope**: Pure black screen with bright green vector traces and scanline bloom. Visually dated and overly cliché for math visualizers.

## 3. Design System Tokens
- **Palette**: Slate Ground `#131517`, Plate Surface `#0b0d0f`, Console Surface `#1a1d21`, Hairline Border `#2c3138`, Warm Ivory Ink `#f0ece1`, Muted Brass Ink `#b3a895`, Brushed Brass Accent `#d4a656`, Active Amber `#e8be6b`.
- **Typography**: Display serif (`Georgia, 'Times New Roman', serif`) for the instrument title; clean sans (`'Segoe UI', system-ui, sans-serif`) for controls; `ui-monospace` with `font-variant-numeric: tabular-nums` for `(n, m, a, b)` readouts and segment counts.
- **Layout**: Asymmetric 2-column desktop studio (`1440px`: 62% plate stage / 38% precision acoustic console) collapsing cleanly to a single-column vertical flow at `390px` with full-width square plate above compact controls.
- **Accessibility & Motion**: Visible brass focus rings, ARIA live readout for mode updates, Web Audio sine audition muted by default, and `prefers-reduced-motion` disabling sand shimmer.
