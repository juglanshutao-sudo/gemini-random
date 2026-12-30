# Independent Adversarial Review & V2 Remediation Log — P10 (`shallow-water-saint-venant-wave-sandbox--g23c--p10`)

- **Batch**: `20261231-g23c`
- **Independent Adversarial Reviewers**: `1` (read-only subagents)
- **Remediation Summary**: Enforced full characteristic CFL (|u|+sqrt(gh)) with adaptive substepping & strict_cfl guard preventing NaN blowups; zeroed dry-bed velocities; added full nonlinear advection + Pause/Step/Reset/Presets/HUD to web/app.js.
- **Post-Remediation Verification**: All unit tests (`unittest discover -s tests`) and applicable benchmark / JS syntax checks passed on V2/V3.
