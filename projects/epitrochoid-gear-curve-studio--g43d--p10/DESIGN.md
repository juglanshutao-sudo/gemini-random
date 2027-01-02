# DESIGN — Epitrochoid & Planetary Gear-Train Studio

- **Aesthetic Direction:** Swiss Mechanical Horology Gear-Train Plate (crisp light machined-steel drafting plate with blued-steel pitch geometry and ruby-jewel stylus).
- **Surface Mode:** Operate (precision kinematic drafting tool).
- **Palette Tokens (`:root`):**
  - `--bg-steel: #F5F6F8` (machined steel ivory page ground)
  - `--surface-plate: #FFFFFF` (stage and bezel plate cards)
  - `--surface-recess: #ECEFF3` (drafting well and readout plate)
  - `--border-machined: #CBD2DC` (fine machined rule)
  - `--border-strong: #8E9BAE` (pitch-circle and secondary border)
  - `--ink-gunmetal: #181C24` (primary ink and tracing arm)
  - `--ink-muted: #4A5568` (secondary labels and legends)
  - `--accent-blued: #1E40AF` (blued-steel trochoid curve and primary action)
  - `--accent-blued-hover: #1D358A` (hover state for primary action)
  - `--accent-ruby: #BE123C` (ruby-jewel stylus, ratio dial, and export outline)
  - `--accent-brass: #8F6214` (planet gear carrier circle)
- **Typography:** UI `"Helvetica Neue", Helvetica, system-ui, -apple-system, sans-serif`; Numeric `ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace` with `tabular-nums`.
- **Layout & Responsive Structure:** Top horology header with live reduced gear-ratio dial (`lobes : revs`); 2-column grid (`minmax(0, 1fr) minmax(290px, 340px)`) placing the square drafting canvas first on the left and parameter bezel on the right; stacks cleanly at `<= 900px` with `overflow-x: clip`.
- **Domain Signature Gesture:** Watchmaker datum crosshairs with 15-degree outer plate ticks, dashed blued-steel sun pitch circle, and pierced ruby-jewel bearing cap at the tracing point.
