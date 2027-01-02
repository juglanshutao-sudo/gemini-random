# DESIGN.md — Bean Curve (Cundy & Rollett 1968) Quartic Studio

## 1. Visual Diagnosis of Prior Version
- Generic `#0f172a` dark-blue page with neon-green curve, default blue slider, and giant pill badge (`border-radius: 999px`).
- Coordinate axes had zero tick marks, labels, or scale indicators; no interactive polar-angle probe, tangent vector, or area shading; cramped on `390px` mobile.

## 2. Three Substantially Distinct Upgrade Directions Considered
1. **Swiss Architectural Drafting Table / Technical Blueprint (Selected)**: Warm drafting vellum (`#fafaf7`), razor-sharp `1px` architectural grid rules (`#d8d5cc`), radius-0 Swiss chrome, deep blueprint cobalt (`#174ea6`) curve with translucent enclosed-area fill, vermilion (`#d13a1f`) live polar radius & tangent probe, and structured side specification sheet.
   - *Why chosen*: Classical algebraic curves (Cundy & Rollett, *Mathematical Models*, 1968) are architectural drafting artifacts; high-key blueprint precision maximizes visual clarity and sets it completely apart from dark-mode templates.
2. **Dark Neon Vector Scope**: Black ground with glowing cyan curve.
   - *Why rejected*: Indistinguishable from the old template and from P01's oscilloscope aesthetic.
3. **Editorial Magazine Essay**: Multi-column prose with small inline figure.
   - *Why rejected*: Demotes the interactive geometric curve from primary hero to passive thumbnail.

## 3. Design Tokens & Craft Rules
- **Palette**: `--vellum: #fafaf7`, `--sheet: #ffffff`, `--ink: #141413`, `--ink-muted: #5c5a54`, `--rule: #dad7ce`, `--cobalt: #174ea6`, `--vermilion: #d13a1f`.
- **Typography**: Clean Swiss neo-grotesque sans (`"Inter", "Helvetica Neue", "PingFang SC", sans-serif`) + monospace (`tabular-nums`) for equations, coordinates, and residual verification.
- **Layout**: Asymmetric 2-column drafting desk (`1fr` canvas plate + `360px` technical spec column) on desktop, stacking cleanly below `920px` (`390px` mobile verified).
- **Preserved Contracts**: Exact implicit equation `x^4 + x^2 y^2 + y^4 = a x (x^2 + y^2)`, polar form `r(θ) = a cos(θ) / (cos^4 θ + cos^2 θ sin^2 θ + sin^4 θ)`, `#aSlider`, `#aVal`, `#resBadge`, `#cv`, 100% offline.
