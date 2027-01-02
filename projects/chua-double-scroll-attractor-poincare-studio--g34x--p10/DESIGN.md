# DESIGN.md — Chua Double-Scroll Attractor & Poincaré Studio

- **Aesthetic Direction**: Tektronix CRT Phosphor Lab — analog chaos oscilloscope chassis with deep obsidian glass, etched graticule lines, and restrained scanline texture.
- **Color Tokens (`:root`)**:
  - `--bg: #090E0C`, `--surface: #0D1411`, `--surface-elevated: #121C18`, `--scope-bg: #050907`
  - `--border: #1F332B`, `--border-strong: #2E4A3E`
  - `--text: #DDF7EC`, `--text-muted: #8BB3A2`
  - `--phosphor: #38E8A5`, `--phosphor-dim: #1F7A59`
  - `--amber: #F59E0B`, `--amber-soft: #FBBF24`
- **Typography**: System-offline monospace stack (`"JetBrains Mono", "IBM Plex Mono", "SFMono-Regular", ui-monospace, Menlo, Consolas, monospace`) for readouts, telemetry, and headers; sans-serif (`"IBM Plex Sans", "Inter", system-ui`) for labels. All numeric readouts use `tabular-nums`.
- **Layout & Responsiveness**: Two-column workbench (`minmax(270px, 320px)` rack + flexible CRT scope viewport). Collapses to a single column below `900px` and stacks action buttons below `420px` with `overflow-x: clip` and zero horizontal overflow.
- **Accessibility & Motion**: Explicit `<label for>` + `aria-label` on every control, high-visibility `:focus-visible` amber ring, `aria-live="polite"` telemetry, and `@media (prefers-reduced-motion: reduce)` halting automatic camera rotation and disabling scanlines.
- **Signature Gesture**: Graticule-ruled Poincaré cross-section inset (`y = 0`, `x vs z`) with amber hit markers embedded directly inside the phosphor oscilloscope frame, paired with live emerald-to-amber lobe coloring.
