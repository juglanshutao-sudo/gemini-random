# DESIGN.md — Apollonian Gasket & Descartes Circle Theorem Studio

## 1. Aesthetic Direction & Anti-Template Rationale
- **Theme**: *Archival Ivory & Prussian Copper Plate* — warm museum paper (`#F5F2EA`), crisp ink-black serif display (`Georgia, serif`), fine hairline frames (`#D6CFC2`), and translucent geometric circle fills in curated archival palettes (*Prussian Cobalt*, *Burnished Copper*, *Botanical Verdigris*).
- **Macro Layout**: Editorial two-column print folio (generous square gasket plate on the left, structured Descartes parameters & Hausdorff dimension telemetry column on the right), locking cleanly inside `1440×757` desktop viewport with zero scroll.
- **Typography**: Classical serif masthead paired with tabular monospace (`ui-monospace`) for integer curvature bends ($k_1, k_2, k_3, k_4$), area coverage, and Hausdorff dimension ($d_H \approx 1.3057$).

## 2. Substantive Upgrade Directions
1. **High-Contrast Archival Plate**: Upgraded canvas rendering from dark generic neon to crisp archival ivory with legible dark/white bend numerals scaled cleanly to circle radius and zero label crowding.
2. **Structured Curvature Telemetry**: Replaced plain monospace text dump with a clean 2×2 tabular KPI grid (`Seed Bends`, `Circles Packed`, `Max Bend k`, `Area Coverage`) plus an explicit Complex Descartes Theorem formula strip.
3. **Zero-Overflow Desktop & Mobile Ergonomics**: Fixed the old non-responsive flex layout so `1440×900` fits cleanly above the fold and `390×844` stacks smoothly with zero horizontal overflow and balanced title wrapping.

## 3. Tokens & Constraints
- Ground: `#F5F2EA` | Surface: `#FDFCF8` | Border: `#D6CFC2` | Ink: `#17191C` | Muted: `#5A6068` | Accent: `#1B4965`
- Breakpoints: Desktop `>= 880px` (2-column folio); Mobile `< 880px` (single column, responsive square plate).
