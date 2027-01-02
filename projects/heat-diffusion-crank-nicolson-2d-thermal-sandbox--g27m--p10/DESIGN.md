# Design Direction — 2D Thermal Diffusion Bench

- **Aesthetic**: FLIR Infrared Thermal-Camera Bench — dark instrument charcoal shell, recessed titanium controls, magma amber-to-white-hot thermal field, and crisp monospaced probe telemetry.
- **Palette (`:root`)**:
  - `--bg`: `#111317` (instrument charcoal)
  - `--panel`: `#1B1F26` (titanium panel)
  - `--recess`: `#232832` (control surface)
  - `--border`: `#2E3542` / `--border-strong`: `#404A5C`
  - `--text`: `#F1F5F9` (primary label)
  - `--muted`: `#9BA6B6` (secondary label, WCAG AA >= 4.5:1)
  - `--hot`: `#F97316` / `--peak`: `#FDE047` (thermal magma ramp & heat source probe)
  - `--sink`: `#38BDF8` (cool-blue heat-sink probe & focus ring)
  - `--ok`: `#34D399` / `--warn`: `#FB7185` (CFL stability status)
- **Typography**: System neo-grotesque UI paired with tabular monospace telemetry (`ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`).
- **Layout & Responsive**: Two-column CSS Grid (`310px` camera console + centered square 48×48 sensor array with vertical magma colorbar). Stacks cleanly below `900px` with sensor array on top; zero horizontal overflow at `390px`.
- **Signature Interaction**: Direct click/drag thermal probe painting (switching between `100°` heat source and `0°` heat sink) with live crosshair temperature readout and ADI vs. FTCS CFL stability badge.
