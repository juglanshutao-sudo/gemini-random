# DESIGN.md — Double Pendulum: RK4 vs Symplectic Chronometer

- **Aesthetic Direction**: Precision Horology & Brass Chronometer — deep anthracite casing framing a dark azimuth dial, brushed brass RK4 primary arm, silver-cyan symplectic midpoint arm, and ivory enamel telemetry cards.
- **Root Palette Tokens**: `--bg-anthracite: #121417`, `--bg-case: #1a1d22`, `--bg-dial: #0d0f12`, `--bg-enamel: #f3efe6`, `--ink-ivory: #f3efe6`, `--ink-pewter: #a3abb6`, `--brass: #d9a441`, `--silver-cyan: #5ec2e6`, `--rose-copper: #d18488`, `--border-hairline: #2b313a`.
- **Typography Stack**: Display serif (`Georgia, "Palatino Linotype", "Times New Roman", serif`), UI sans (`system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`), tabular monospace (`ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`) for readouts.
- **Layout & Responsive**: Two-column workbench (`minmax(0, 1fr) 300px`) stacking to a single column below `900px`; enamel readout cards stack below `560px`; `overflow-x: clip` prevents horizontal scroll at `390px`.
- **Accessibility**: Explicit `<label for="...">` bindings, `aria-label` on canvases and controls, high-contrast ivory-on-anthracite and dark-ink-on-enamel text, `:focus-visible` silver-cyan rings, and `prefers-reduced-motion` support.
- **Domain Signature Gesture**: Graduated azimuth bezel dial behind the jewel-capped pivot paired with a live rolling `|ΔE(t)|` energy-drift strip chart contrasting brass RK4 secular drift against bounded silver-cyan symplectic error.
- **Offline Integrity**: Zero external CDNs, fonts, or network assets.
