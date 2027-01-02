# DESIGN.md — Hopfield Associative Memory Core-Memory Console

- **Aesthetic Direction**: Analog Neural Core-Memory Energy-Landscape Console — vintage computer cream chassis paired with an iron-slate telemetry bezel, copper-wire active neuron cores, and a teal Lyapunov energy curve.
- **Exact `:root` Color Tokens**:
  - `--bg-cream: #F4F1EA` | `--surface-card: #FAF8F3`
  - `--console-slate: #1B222C` | `--console-inner: #242E3B` | `--console-text: #F4F1EA`
  - `--ink-primary: #1B222C` | `--ink-muted: #525B68` | `--border-bezel: #CFC9BC`
  - `--copper-active: #C2410C` | `--copper-hover: #9A3412` | `--copper-soft: #FED7AA`
  - `--teal-energy: #0D9488` | `--teal-bright: #2DD4BF`
- **Typography Tokens**:
  - `--font-sans: system-ui, -apple-system, "Segoe UI", sans-serif`
  - `--font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace` (tabular numerals for energy and overlap)
- **Layout & Responsive Structure**:
  - Iron-slate console header with live rule & `E(s)` readouts -> horizontal control rack -> 2-column workbench (7×7 core-memory matrix left, Lyapunov energy curve + `X`/`O`/`T` cosine overlap bars right).
  - Stacks at `@media (max-width: 900px)` with fluid responsive canvases (`aspect-ratio: 1 / 1` and `460 / 220`) and `overflow-x: clip`.
- **Domain Signature Gesture**: Tactile copper-ring ferrite core matrix synchronized with a live teal Lyapunov energy-descent curve plotting monotonic convergence across each asynchronous recall sweep.
- **Accessibility & Motion**: Scaled pointer hit-testing for the 7×7 canvas, visible `:focus-visible` copper outlines, cancellable `requestAnimationFrame` recall animation, and instant convergence under `prefers-reduced-motion`.
