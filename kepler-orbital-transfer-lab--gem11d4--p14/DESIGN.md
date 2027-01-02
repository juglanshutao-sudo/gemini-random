# DESIGN.md — Hohmann vs Bi-Elliptic Orbital Transfer Lab

## 1. Aesthetic Direction & Anti-Template Rationale
- **Theme**: *Apollo Mission Control Telemetry Console* — deep space charcoal (`#0A0F14`), crisp hairline instrument frames (`#1E2B38`), telemetry cyan (`#38BDF8`) for 2-burn Hohmann transfer, solar amber (`#F59E0B`) for 3-burn Bi-elliptic transfer, and emerald (`#34D399`) for the verified fuel-optimal verdict.
- **Macro Layout**: Mission telemetry console with centered orbital radar plot on the left (`620×620` internal resolution, radial range ticks, burn-node callouts `Δv₁`, `Δv₂`, `Δv₃`, and crisp legend) and structured Vis-Viva delta-v comparison + crossover gauge on the right, fitting strictly inside `1440×900` with zero scroll.
- **Typography**: Clean technical sans (`system-ui`) paired with tabular monospace (`ui-monospace`) for orbital radius ratios, $\Delta v / v_1$ budgets, and Keplerian time-of-flight readouts.

## 2. Substantive Upgrade Directions
1. **Calibrated Orbital Plot & Burn Markers**: Upgraded the orbital plot with subtle concentric radar guides, labeled circular orbits ($r_1$, $r_2$), apogee marker ($r_b$), crisp burn-node indicators, and high-contrast transfer ellipses without overlapping labels.
2. **Side-by-Side Δv Budget Bars & Crossover Indicator**: Replaced plain text paragraphs with visual $\Delta v$ comparison bars, explicit $r_2/r_1 > 11.9388$ and $> 15.5815$ regime pills, and preset orbital ratios (*GEO 6.6×*, *Crossover 12.0×*, *Deep-Space 18.0×*).
3. **Viewport-Locked Desktop & Mobile Ergonomics**: Fits completely inside `1440×900` with zero clipping or vertical scrollbar, and stacks cleanly at `390×844` with zero horizontal overflow.

## 3. Tokens & Constraints
- Ground: `#0A0F14` | Console Panel: `#101820` | Border: `#213040`
- Primary Ink: `#E8EFF7` | Muted Ink: `#8FA3B8` | Hohmann Cyan: `#38BDF8` | Bi-Elliptic Amber: `#F59E0B` | Optimal Emerald: `#34D399`
- Breakpoints: Desktop `>= 880px` (2-column console); Mobile `< 880px` (single column, full-width sliders).
