# DESIGN.md — Rush Hour Sliding-Block & Optimal BFS Planner

## 1. Aesthetic Direction & Anti-Template Rationale
- **Theme**: *Industrial Traffic Control & Asphalt Lot* — deep asphalt charcoal (`#14181F`), painted 6×6 parking-lot grid lines (`#2B3340`), high-visibility hazard-orange exit bay (`#F97316`), and distinct matte-enamel vehicles with crisp selection glow and directional cues.
- **Macro Layout**: Two-column traffic dispatch workbench (responsive 6×6 lot with integrated EXIT bay on the left, structured level selector + BFS optimal solver + vehicle slide controls on the right), fitting strictly inside `1440×757` desktop and `390×844` mobile with zero overflow.
- **Typography**: Industrial geometric sans (`system-ui`) paired with tabular monospace (`ui-monospace`) for vehicle IDs (`X`, `A`–`G`), move counter, and BFS states explored.

## 2. Substantive Upgrade Directions
1. **Percentage-Based Responsive 6×6 Lot**: Replaced hardcoded `396px` + protruding `-18px` exit tag (which overflowed `390px` mobile) with pure percentage CSS coordinates inside a responsive square lot + inline EXIT indicator.
2. **Painted Lot Grid & Clear Vehicle Selection**: Added crisp 6×6 bay markings, row-3 escape lane highlight, directional slide buttons (`Slide Back` / `Slide Forward`), and live move & BFS optimal-length readouts.
3. **Zero-Overflow Desktop & Mobile Ergonomics**: Clean above-the-fold fit at `1440×900` and comfortable touch controls at `390×844`.

## 3. Tokens & Constraints
- Ground: `#14181F` | Panel: `#1C222D` | Asphalt Lot: `#181E27` | Hazard Accent: `#F97316` | Target Car X: `#E11D48`
- Breakpoints: Desktop `>= 820px` (2-column dispatch); Mobile `< 820px` (single column, zero overflow).
