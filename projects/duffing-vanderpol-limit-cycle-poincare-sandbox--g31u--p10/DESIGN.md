# DESIGN.md — Duffing & Van der Pol Phase Bench

- **Aesthetic Direction**: Analog Modular Synth Phase Bench — matte Eurorack charcoal faceplate with tactile hairline dividers, silkscreen labels, warm tungsten limit-cycle traces, and seafoam Poincaré strobe dots.
- **Root Palette Tokens**: `--rack-bg: #16181d`, `--faceplate: #1e2128`, `--scope-bg: #101216`, `--tungsten: #f28c28`, `--seafoam: #34d399`, `--silkscreen: #eceff4`, `--silkscreen-muted: #9aa4b2`, `--hairline: #2d323d`.
- **Typography Stack**: UI sans (`system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`), tabular monospace (`ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`) for silkscreen parameters, axis labels, and stroboscopic readouts.
- **Layout & Responsive**: Single Eurorack module with a 5-cell hairline control strip above a 2-column oscilloscope grid; collapses to 2-column/1-column controls and stacked scopes below `900px` and `480px` with `overflow-x: clip`.
- **Accessibility**: Explicit `<label for="...">` bindings, `aria-label` on controls and canvases, `aria-live="polite"` status strip, high-contrast seafoam `:focus-visible` outlines, and `prefers-reduced-motion` support.
- **Domain Signature Gesture**: Hardware-inspired faceplate mounting screws, crisp oscilloscope graticule grids with labeled axes, warm tungsten orange phase trajectory, and seafoam stroboscopic Poincaré dots.
- **Offline Integrity**: Zero external CDNs, fonts, or network assets.
