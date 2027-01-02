# DESIGN.md — Connect Four Negamax Alpha-Beta & Threat Coach

## 1. Aesthetic Direction & Anti-Template Rationale
- **Theme**: *Mid-Century Parlor Tabletop Edition* — warm cream linen ground (`#F6F2E8`), tactile royal navy game cabinet (`#1B3B6F`) with recessed circular wells, glossy crimson (`#D62828`) and honey-gold (`#F4A261`) game discs, and crisp editorial ink (`#18181B`).
- **Macro Layout**: Centered single-column tabletop folio (title + player chips → compact control bar → aligned 7-column score ticker + tactile 7×6 cabinet → status bar), fitting cleanly inside `1440×757` desktop and `390×844` mobile with zero overflow.
- **Typography**: Editorial serif (`Georgia, serif`) title paired with tabular monospace (`ui-monospace`) column evaluation readouts (`C1–C7`, `WIN`, `LOSS`, heuristic scores).

## 2. Substantive Upgrade Directions
1. **Responsive Tactile Game Cabinet**: Replaced hardcoded `64px` cells (which overflowed `390px` mobile) with responsive `clamp` column widths, realistic recessed holes, and aligned top column-score badges highlighting the Negamax-recommended column.
2. **Immediate Visual Polish & Player Legend**: Added crisp Red (You) vs. Gold (AI) disc indicators in the header bar and a clear, high-contrast status bar reporting AI move, heuristic evaluation, and visited node count.
3. **Zero-Overflow Desktop & Mobile Fit**: Entire cabinet, column scores, controls, and status sit comfortably above the fold on both `1440×900` and `390×844`.

## 3. Tokens & Constraints
- Ground: `#F6F2E8` | Card: `#FFFFFF` | Cabinet: `#1B3B6F` | Red Disc: `#D62828` | Gold Disc: `#E9A825`
- Breakpoints: Desktop `>= 560px` (`58px` cells); Mobile `< 560px` (`calc((100vw - 84px)/7)` cells, zero overflow).
