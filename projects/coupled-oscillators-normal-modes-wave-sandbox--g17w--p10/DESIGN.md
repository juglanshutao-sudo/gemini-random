# DESIGN.md — Acoustic Luthier String & Tuning Bench

- **Aesthetic**: Acoustic Luthier String & Tuning Bench — warm spruce parchment, rosewood charcoal ink, brass harmonic highlights, and cerulean steel-string curves.
- **Surface Mode**: Operate / Acoustic Physics Bench.
- **Color Tokens (`:root`)**:
  - `--bg: #F8F4EC` (warm spruce parchment)
  - `--surface: #EFE8D9` (control bench tray)
  - `--plate: #FFFDF8` (instrument plate & readout cards)
  - `--border: #D2C5AC` / `--border-strong: #A69578`
  - `--ink: #231F1E` (rosewood charcoal) / `--ink-muted: #5C5249`
  - `--brass: #B47B2B` / `--brass-dark: #8A5B18` (active mode controls & dominant harmonic bar, `--brass-ink: #FAF6EE`)
  - `--string: #2B6CB0` (steel-string cerulean waveform & secondary harmonic bars)
- **Typography**: `Georgia, "Times New Roman", serif` for bench/plate titles, `system-ui, sans-serif` for controls, `ui-monospace` with `tabular-nums` for energies and mode numbers.
- **Layout & Responsive**: Two-column bench (`308px minmax(0, 1fr)`) capped at `1320px`; collapses to single-column stack at `@media (max-width: 900px)` with `2x2` energy readout strip.
- **Signature Gesture**: Quick mode-number selector strip (`1`–`6`) synced with the mode slider, nut/bridge end posts on fixed strings, brass-ringed masses, and dominant harmonic bar highlight.
- **Accessibility**: `:focus-visible` cerulean rings, explicit `<label for>` associations, `aria-live="polite"` energy strip, disabled state for out-of-range mode buttons, `@media (prefers-reduced-motion: reduce)`.
