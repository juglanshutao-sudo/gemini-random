# DESIGN.md — Reversi (Othello) Arena & Alpha-Beta AI Coach

## 1. Aesthetic Direction & Anti-Template Rationale
- **Theme**: *Tournament Mahogany & Baize Felt Table* — deep espresso walnut (`#18120E`), rich tournament baize green (`#175938`) 8×8 board with brass coordinate indices (`A–H`, `1–8`), and glossy 3D beveled obsidian & ivory discs.
- **Macro Layout**: Asymmetric tabletop arena (framed tournament board with coordinate rails on the left, compact walnut telemetry & Alpha-Beta coach panel on the right), fitting strictly inside `1440×900` with zero scroll.
- **Typography**: Classical serif (`Georgia, serif`) tournament masthead paired with crisp tabular monospace (`ui-monospace`) for live score, search depth, node count, and pruning telemetry.

## 2. Substantive Upgrade Directions
1. **Authentic Tournament Board Framing**: Added mahogany wood bezel, brass `A–H` / `1–8` algebraic coordinate rails, star-point dots, and subtle luminous brass rings indicating legal moves (plus coach-suggested square highlight).
2. **Visual Disc Score Bar & Telemetry**: Replaced plain text score strings with a tactile two-sided obsidian/ivory score card, live dominance progress bar, and crisp Alpha-Beta search stats (`eval`, `nodes`, `prunes`).
3. **Viewport-Locked Desktop & Mobile Fit**: Sized the board cleanly to fit `1440×900` above the fold and stacked ergonomically on `390×844` with zero horizontal overflow and responsive square cells.

## 3. Tokens & Constraints
- Ground: `#130E0B` | Walnut Panel: `#1E1712` | Baize Felt: `#175938` | Brass Accent: `#D4A853`
- Primary Ink: `#F5EFE6` | Muted Ink: `#A89F91` | Border: `#352A22`
- Breakpoints: Desktop `>= 860px` (2-column arena); Mobile `< 860px` (single column, zero horizontal overflow).
