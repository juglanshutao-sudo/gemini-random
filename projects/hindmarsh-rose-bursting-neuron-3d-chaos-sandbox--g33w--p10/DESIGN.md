# DESIGN.md — Hindmarsh-Rose 3D Bursting Neuron Electrophysiology Rack

- **Aesthetic Direction**: Neurobiology Burst-Spike Electrophysiology Rack — dark lab oscilloscope chassis with engraved monospace telemetry, high-contrast dual traces, and zero decorative clutter.
- **Exact `:root` Color Tokens**:
  - `--bg-rack: #0E1319` | `--surface-panel: #151C25` | `--surface-control: #1A232E` | `--surface-scope: #090D12`
  - `--border-bezel: #273240` | `--border-strong: #3A495C`
  - `--text-primary: #F1F5F9` | `--text-muted: #94A3B8`
  - `--trace-spike: #F59E0B` | `--trace-adapt: #34D399` | `--trace-burst: #FB7185`
- **Typography Tokens**:
  - `--font-sans: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`
  - `--font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace` (tabular numerals for telemetry)
- **Layout & Responsive Structure**:
  - Rack header + 5-cell live telemetry strip -> 2-column oscilloscope grid (3D phase portrait + `x(t)/z(t)` trace) -> bottom control deck with regime presets and parameter sliders.
  - Stacks to 1 column at `@media (max-width: 900px)` with `overflow-x: clip` and responsive canvas `aspect-ratio: 520 / 420`.
- **Domain Signature Gesture**: Drag-to-orbit 3D phase portrait `(x, y, z)` paired with dual-channel amber membrane potential `x(t)`, mint slow adaptation `z(t)`, and coral spike-burst highlights (`x >= 0.5`).
- **Accessibility & Motion**: Fixed mismatched HTML/JS IDs, visible `:focus-visible` amber outlines, `aria-live` status badge, CSV Blob URL revocation, and `prefers-reduced-motion` disables auto-orbit by default.
