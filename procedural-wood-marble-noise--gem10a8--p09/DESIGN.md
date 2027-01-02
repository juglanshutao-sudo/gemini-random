# DESIGN.md — Procedural fBm Wood, Marble & Domain-Warped Noise Studio

## 1. Aesthetic Direction & Differentiation
- **Chosen World**: Architectural Material Sample Plinth
- **Skills Applied**: `antigravity-designer` (`46667ef`), `frontend-design` (`719bc4d`), `web-design-engineer` (`bd5d426`), `impeccable` (`a4c4862`).

## 2. Explored Design Directions (>=3)
- 1. **Architectural Material Sample Plinth (Selected)**: Warm gallery stone `#1c1b19`, framed `420x420` seamless specimen tile on centered dark plinth, horizontal 3-column bottom specification deck with brushed brass accents.
- 2. **Small 320px Card with Right Sidebar**: Cramped thumbnail next to dark GitHub panel (rejected).
- 3. **Full-Bleed Background Texture**: Floating glass controls over tiled noise (rejected—hurts text legibility).

## 3. Concrete Craft & Layout Decisions
- Enlarged material specimen from 320x320 to 420x420 framed like an architectural stone/timber swatch tile.
- Organized material selector, 3 spectral sliders (Octaves, Frequency, Warp Gain), and render telemetry into a clean 3-column bottom deck.
- Preserved deterministic Perlin permutation table, fBm turbulence, and requestAnimationFrame throttling.

## 4. Verification Gate
- `design_kit.py audit index.html`: 0 errors.
- Real headless Chromium screenshots captured in `polish_evidence/` (`before_1440.png`, `before_390.png`, `after_1440.png`, `after_390.png`).
- Zero horizontal overflow at `1440x900` and `390x844`; zero console `SEVERE` errors; all interactive functional regression checks PASS.
