# Design System — Gielis Superformula 2D Bio-Shape & SVG Studio (`superformula-gielis-morph-studio--gem12e7--p09`)

## Aesthetic Direction
**Botanical Herbarium & Sage Plate**: Inspired by Ernst Haeckel and natural-history botanical folios, shifting away from generic neon-on-navy toward warm linen parchment, deep forest sage ink, and subtle terracotta highlights so organic polar contours read like pressed botanical specimens.

## Color & Material Tokens
- **Parchment Ground (`--bg`)**: `#f4f1ea`
- **Folio Surface (`--surface`)**: `#fbf9f4` with `#d7d1c3` hairline rules
- **Specimen Plate (`--plate`)**: `#f7f4ec` with faint polar reticle lines
- **Forest Sage (`--sage`)**: `#1b4332` primary contour stroke & headers; `rgba(45, 106, 79, 0.16)` translucent specimen fill
- **Botanical Terracotta (`--terra`)**: `#a44a3f` parameter readouts & primary accent sliders
- **Primary Ink (`--ink`)**: `#1c2621`; **Muted Ink (`--muted`)**: `#5c6861`

## Typography & Bug Fixes
- **Display Serif**: `Georgia, "Times New Roman", serif` for folio headings.
- **Unicode Formula Fix**: Replaces the unrendered raw LaTeX string `$r(\phi)=...$` from the original page with properly typeset Unicode HTML math (`r(φ) = (|cos(mφ/4)/a|ⁿ² + |sin(mφ/4)/b|ⁿ³)^(-1/n₁)`).
- **Tabular Monospace**: `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` with `font-variant-numeric: tabular-nums` for `r_max`, Area, Perimeter, and Isoperimetric Circularity `4πA/P²`.

## Layout & Responsive Strategy
- **Desktop (`1440×900`)**: Asymmetric specimen-first 2-column folio (`340px` herbarium parameter & telemetry column + centered polar specimen plate) calibrated to fit within `755px` height without fold clipping.
- **Mobile (`390×844`)**: Specimen plate stacks above parameter sliders and SVG export button with zero horizontal overflow.
