# Design Note — Planetary Orrery & Harmonic Drafting Desk

- **Aesthetic direction:** Planetary orrery & harmonic drafting desk. Deep midnight slate viewport, serif observatory title, restrained brass/champagne orbits, and crisp coral traced contours.
- **Color tokens (`:root`):**
  - `--bg: #0E131F` (deep midnight slate)
  - `--panel: #141B2B` (drafting console)
  - `--panel-inset: #0B0F19` (orrery viewport)
  - `--ink: #EEF2F7` (crisp chalk white)
  - `--muted: #93A4BA` (celestial annotation)
  - `--border: #253046` (structural rule)
  - `--border-strong: #394865` (viewport bezel)
  - `--champagne: #E5C07B` (warm champagne epicycle rings & phasor arms)
  - `--coral: #FB7185` (crisp coral traced contour & nib)
- **Typography:** Georgia / Palatino serif title; system sans controls; tabular monospace for `K / N` spectrum badge, phase `t`, and energy retention readouts.
- **Layout & responsive:** Two-column drafting viewport (4:3 orrery canvas + harmonic amplitude spectrum bar chart) alongside a 310px control panel; stacks cleanly at `<= 900px` with zero horizontal overflow at 390px.
- **Domain signature gesture:** Drag on the midnight viewport to sketch any custom closed contour; it resamples via `resampleContour`, computes `complexDFT`, and animates the concentric champagne epicycle chain while tracing the coral contour.
- **Accessibility & motion:** High-contrast labels, `:focus-visible` champagne rings, `aria-live` harmonic badge, `aria-pressed` presets, and `prefers-reduced-motion` static full-contour preview default.
