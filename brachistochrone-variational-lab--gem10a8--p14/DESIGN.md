# DESIGN.md — Brachistochrone Variational Descent Lab

## 1. Aesthetic Direction & Differentiation
- **Chosen World**: Enlightenment Slate-Chalkboard Physics Apparatus
- **Skills Applied**: `antigravity-designer` (`46667ef`), `frontend-design` (`719bc4d`), `web-design-engineer` (`bd5d426`), `impeccable` (`a4c4862`).

## 2. Explored Design Directions (>=3)
- 1. **Enlightenment Slate-Chalkboard Apparatus (Selected)**: Deep slate-green board `#101c19`/`#162622`, subtle chalk calibration grid, luminous gold Cycloid vs sky Parabola vs coral Straight Line, bottom 3-column stopwatch deck.
- 2. **Bright Educational Toy**: Cartoon primary colors on white (rejected—lacks 1696 Bernoulli historical gravitas).
- 3. **Right-Sidebar Dark Card**: Standard 2-column dashboard (rejected for layout diversity across batch).

## 3. Concrete Craft & Layout Decisions
- Expanded track canvas to 840x430 with subtle 0.5m chalk calibration grid and explicit A(0,0) / B(X,Y) coordinate markers.
- Built a 3-column bottom apparatus deck separating geometry sliders, live stopwatch readouts, and the gold Restart Race trigger.
- Verified exact variational descent ordering (Cycloid 1.1373s < Parabola 1.1948s < Straight Line) alongside `verify_brachistochrone.py` PASS.

## 4. Verification Gate
- `design_kit.py audit index.html`: 0 errors.
- Real headless Chromium screenshots captured in `polish_evidence/` (`before_1440.png`, `before_390.png`, `after_1440.png`, `after_390.png`).
- Zero horizontal overflow at `1440x900` and `390x844`; zero console `SEVERE` errors; all interactive functional regression checks PASS.
## Round-3 Blind Critic Remediation
- Replaced canvas-scaled `A (0, 0)` and `B (4.0m, 2.0m)` badges with responsive HTML coordinate pills anchored to canvas coordinates (`font-size: clamp(11.5px, 1.05vw, 13px)`) so mobile readability never drops below 11.5px.
- Raised major/minor gridline contrast (`0.22`/`0.09`), added axis spines and numeric meter ticks (`0`–`4m`, `0`–`2m`) with responsive mobile font scaling.
- Added a parametric curve equation strip beneath the canvas and balanced mobile grid rows to eliminate bottom dead void.
