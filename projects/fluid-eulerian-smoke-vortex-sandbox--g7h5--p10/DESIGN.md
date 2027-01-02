# Design Note — Schlieren Smoke-Chamber Console

- **Aesthetic direction:** Wind-tunnel Schlieren & smoke-chamber instrumentation console. Machined flat borders, zero decorative glow, dark observation viewport anchored by a live telemetry strip.
- **Color tokens (`:root`):**
  - `--bg: #0A0D12` (chamber black)
  - `--panel: #10151D` (console slate)
  - `--panel-inset: #0C1016` (telemetry/control inset)
  - `--ink: #E8EEF5` (primary readout)
  - `--muted: #8FA3B8` (labels & metadata)
  - `--border: #222C3A` (structural hairline)
  - `--border-strong: #324155` (active frame)
  - `--smoke: #93C5FD` (silver-blue smoke plumes)
  - `--vort: #F59E0B` (vorticity amber)
  - `--ok: #34D399` (running indicator)
- **Typography:** System sans for headings/controls; tabular monospace (`ui-monospace`) for telemetry readouts and solver parameters.
- **Layout & responsive:** 6-column telemetry strip over a 2-column viewport + 320px control deck; collapses cleanly to 1 column at `<= 900px` with 3-col / 2-col telemetry wrapping and `aspect-ratio: 1 / 1` canvas sizing.
- **Domain signature gesture:** Pointer drag directly injects dye and momentum into the `StableFluid2D` grid while Schlieren composite rendering overlays amber curl vorticity onto silver-blue plumes.
- **Accessibility & motion:** High-contrast labels, `:focus-visible` amber rings, `aria-pressed` mode toggles, `aria-live` status pill, keyboard shortcuts (`Space`, `R`, `V`), and `prefers-reduced-motion` pause default.
