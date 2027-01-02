# DESIGN.md — Hilbert, Peano & Z-Order Space-Filling Curve Lab

## 1. Aesthetic Direction & Differentiation
- **Chosen World**: Mid-Century Bauhaus Technical Plotter Sheet
- **Skills Applied**: `antigravity-designer` (`46667ef`), `frontend-design` (`719bc4d`), `web-design-engineer` (`bd5d426`), `impeccable` (`a4c4862`).

## 2. Explored Design Directions (>=3)
- 1. **Bauhaus Technical Plotter Sheet (Selected)**: Off-white ground `#f2f4f7`, pure white drafting sheet, top horizontal command bar, Prussian blue `#163e72` to terracotta `#c84b31` perceptually balanced ramp.
- 2. **Dark Terminal Matrix**: Midnight slate with rainbow HSL neon line (rejected due to low perceptual uniformity and dark-card sameness).
- 3. **Split-Screen Comparison Dual-Canvas**: Two canvases side by side (rejected to keep primary 560x560 plotter resolution crisp on mobile and desktop).

## 3. Concrete Craft & Layout Decisions
- Moved controls into a compact top horizontal command bar to differentiate layout from right-sidebar studios.
- Replaced harsh 280-degree HSL rainbow with a perceptually calibrated Prussian-to-Teal-to-Terracotta plotter gradient plus faint drafting grid for N<=16.
- Retained exact Hilbert 2-adic, Peano 3-adic, Morton bit-interleave, and Raster locality metrics.

## 4. Verification Gate
- `design_kit.py audit index.html`: 0 errors.
- Real headless Chromium screenshots captured in `polish_evidence/` (`before_1440.png`, `before_390.png`, `after_1440.png`, `after_390.png`).
- Zero horizontal overflow at `1440x900` and `390x844`; zero console `SEVERE` errors; all interactive functional regression checks PASS.
