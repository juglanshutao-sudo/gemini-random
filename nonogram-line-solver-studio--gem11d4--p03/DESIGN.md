# DESIGN.md — Nonogram (Picross) Puzzle & Exact Line-DP Constraint Solver

## 1. Aesthetic Direction & Anti-Template Rationale
- **Theme**: *Japanese Washi & Sumi Ink Monograph* — warm handmade washi paper (`#FAF7F0`), crisp sumi ink (`#1C1917`), vermilion hanko-seal primary CTA (`#B91C1C`), and refined charcoal-filled puzzle tiles.
- **Macro Layout**: Centered single-column monograph folio (double-ruled masthead → unified control strip → generous centered Nonogram grid with crisp clue headers → high-contrast status bar), visually distinct from all sidebar-based studios.
- **Typography**: Editorial serif (`Georgia, serif`) title paired with tabular monospace (`ui-monospace`) row/column run-length clues so multi-digit numbers align cleanly.

## 2. Substantive Upgrade Directions
1. **Default 7×7 Rocket Puzzle & Tactile Cell States**: Defaults to the richer `7×7 Rocket` puzzle (while keeping `5×5 Heart` selectable) with bold outer frame, crisp filled sumi tiles, subtle vermilion cross (`×`) markers, and live satisfied-clue visual feedback.
2. **Unified Top Toolbar & Status Readout**: Replaces generic dark-slate buttons with a structured light-paper action bar (`Solve (Line-DP)` in vermilion seal accent, `Check`, `Clear`, and clean puzzle selector) plus a concise solver-pass status bar.
3. **Zero-Overflow Desktop & Mobile Ergonomics**: Scales cell dimensions responsively (`44px` on desktop, `36px` on `390px` mobile) so the entire puzzle, controls, and status fit cleanly above the fold on both `1440×900` and `390×844`.

## 3. Tokens & Constraints
- Ground: `#FAF7F0` | Card: `#FFFFFF` | Sumi Ink: `#1C1917` | Muted Ink: `#6B655D` | Vermilion Accent: `#B91C1C`
- Breakpoints: Desktop `>= 640px` (`44px` cells); Mobile `< 640px` (`34px` cells, zero horizontal overflow).
