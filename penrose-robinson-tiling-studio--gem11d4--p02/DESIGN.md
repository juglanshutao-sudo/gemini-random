# DESIGN.md — Penrose P3 Rhomb Aperiodic Tiling Studio

## 1. Aesthetic Direction & Anti-Template Rationale
- **Theme**: *Alabaster & Architectural Terracotta Print* — warm archival alabaster (`#F5F0E6`), crisp ink-black typography (`#18181B`), deep architectural indigo (`#1E3A5F`) thick rhombs and burnt terracotta (`#C85A32`) thin rhombs with fine paper-white seam hairlines.
- **Macro Layout**: Editorial two-column print folio (generous square tiling plate on the left, structured typographic specification & Golden Ratio convergence telemetry column on the right), fitting strictly inside `1440×900` with balanced margins.
- **Typography**: Editorial serif (`Georgia, serif`) headline paired with clean sans labels and tabular monospace telemetry (`ui-monospace`) for exact $\varphi = (1+\sqrt{5})/2$ convergence readouts.

## 2. Substantive Upgrade Directions
1. **High-DPI Architectural Tiling Plate**: Upgraded canvas to `640×640` with crisp anti-aliased rhomb edges, paper-toned ground, and curated architectural palettes (*Indigo & Terracotta*, *Forest & Ochre*, *Obsidian & Brass*) plus an explicit Thick/Thin rhomb swatch legend.
2. **Golden Ratio Convergence Bar & Telemetry**: Added a clean visual convergence gauge showing how Thick:Thin approaches $\varphi = 1.618034$ across deflation generations 0–6, alongside a 2×2 tabular KPI grid.
3. **Zero-Overflow Desktop & Mobile Ergonomics**: Locked desktop layout inside `1440×900` with refined padding and stacked mobile view at `390×844` with balanced title wrapping (`text-wrap: balance`) and full-width touch controls.

## 3. Tokens & Constraints
- Ground: `#F5F0E6` | Surface: `#FDFBF7` | Border: `#D6CEC0`
- Ink: `#18181B` | Muted: `#5C5852` | Primary Accent: `#1E3A5F` | Secondary Accent: `#C85A32`
- Breakpoints: Desktop `>= 880px` (2-column folio); Mobile `< 880px` (single column, zero horizontal overflow).
