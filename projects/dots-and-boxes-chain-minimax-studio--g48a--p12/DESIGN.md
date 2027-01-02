# DESIGN.md — Dots & Boxes Strategy Pad

- **Aesthetic**: Graph-Paper Notebook Strategy Pad (warm cream ruled grid paper inked with two distinct fountain pens).
- **Palette (`:root`)**:
  - `--bg: #FCFBF7` (warm cream paper) with 24px CSS grid lines `rgba(120, 113, 108, 0.14)`
  - `--paper: #FFFFFF` / `--paper-tint: #F5F2EA`
  - `--ink: #262626` / `--ink-muted: #57534E`
  - `--blue: #2563EB` (fountain-pen royal blue — Player strokes & claimed boxes)
  - `--red: #DC2626` (vermilion ink — AI strokes & claimed boxes)
- **Typography**: System sans for titles and guidance; `ui-monospace` with `tabular-nums` for scores, turn badge, chain counts, and box initials.
- **Layout & Responsive**: Two-column pad (`minmax(0, 1fr) 280px`) pairing the square 3x3 canvas sheet with the Chain-Count HUD and tactical notes; stacks vertically below `820px` with `overflow-x: clip`.
- **Domain Signature Gesture**: Live **Chain-Count HUD** decomposing open boxes into safe (`0–1` sides), 2-sided risk, 3-sided capturable, and claimed, paired with per-player ink tracking on every drawn edge.
- **Accessibility & Offline**: 100% offline, zero external CDN dependencies; `aria-live` turn and stats regions, `:focus-visible` blue outline, and reduced-motion fallback.
