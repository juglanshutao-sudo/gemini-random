# DESIGN — Epicycloid & Optical Caustic Envelope Studio

- **Aesthetic Direction:** Optics Lab Caustic Coffee-Cup & Brass Lens Bench (dark warm-slate laboratory instrument panel framing a golden reflective caustic cup).
- **Surface Mode:** Operate / Experience (interactive mathematical optics instrument).
- **Palette Tokens (`:root`):**
  - `--bg-espresso: #12100E` (page ground)
  - `--surface-charcoal: #1C1917` (control rail and stage cards)
  - `--surface-recessed: #0C0A09` (canvas well and telemetry ledger)
  - `--border-brass: #3A3228` (machined hairline borders)
  - `--border-active: #786448` (hover/secondary button borders)
  - `--text-cream: #F5EFE6` (primary text)
  - `--text-muted: #B8ABA0` (labels and secondary metadata)
  - `--accent-caustic: #F5C451` (epicycloid curve, primary CTA, active readouts)
  - `--accent-amber: #D97706` (optical caustic chords)
  - `--accent-copper: #D4845A` (rolling circle and stylus arm)
- **Typography:** Display `Georgia, "Times New Roman", serif`; UI `"Segoe UI", system-ui, -apple-system, sans-serif`; Telemetry `ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace` with `tabular-nums`.
- **Layout & Responsive Structure:** Brass-ruled header with live `k` badge; 2-column grid (`minmax(280px, 340px) minmax(0, 1fr)`) with left control rail and right responsive `aspect-ratio: 4/3` canvas well; stacks to single column at `<= 900px` with canvas promoted above controls and `overflow-x: clip` on `html, body`.
- **Domain Signature Gesture:** Calibrated brass degree-tick bezel around the reflective coffee-cup ring coupled with live tabular focal telemetry (`Arc Length`, `Area`, `Envelope m`, `Phase`).
