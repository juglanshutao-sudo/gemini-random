# DESIGN.md — Mastermind Codebreaker & Knuth 5-Guess Minimax Coach

## 1. Aesthetic Direction & Differentiation
- **Chosen World**: Tactile Walnut & Ivory Tabletop Board Game
- **Skills Applied**: `antigravity-designer` (`46667ef`), `frontend-design` (`719bc4d`), `web-design-engineer` (`bd5d426`), `impeccable` (`a4c4862`).

## 2. Explored Design Directions (>=3)
- 1. **Walnut & Ivory Tabletop Board (Selected)**: Warm slate-linen tabletop `#eae4d9`, carved walnut board `#2a2019`, inlaid brass accents `#c99d56`, physical enamel pegs and 2x2 black/white key feedback pins.
- 2. **Flat CLI Log Console**: Monospace text log of `[0 0 1 1] -> Black=1` on dark card (rejected—fails tabletop affordance).
- 3. **Candy Toy Plastic Board**: Bright saturated primary UI chrome (rejected as visually noisy).

## 3. Concrete Craft & Layout Decisions
- Replaced plain monospace text history with physical peg-row visual history and authentic 2x2 black/white key-pin indicators.
- Paired a warm walnut game board with a light ivory Knuth Coach card for strong figure-ground contrast.
- Verified full Knuth <=5-turn minimax auto-solve (CRACKED in 4 turns on live regression).

## 4. Verification Gate
- `design_kit.py audit index.html`: 0 errors.
- Real headless Chromium screenshots captured in `polish_evidence/` (`before_1440.png`, `before_390.png`, `after_1440.png`, `after_390.png`).
- Zero horizontal overflow at `1440x900` and `390x844`; zero console `SEVERE` errors; all interactive functional regression checks PASS.
## Round-3 Blind Critic Remediation
- Lifted inactive row contrast by removing heavy row opacity fade, adding warm brass-tinted rims to recessed `.peg-well` and `.pin` sockets, and brightening `≤5 bound` / `Spare` labels to `#ded2bf`.
- Added a compact `Peg Color Key (0–5)` swatch grid inside the right coach panel to eliminate desktop cream dead space while aiding code readability.
- Applied `text-wrap: balance` and responsive sizing to the mobile heading to remove the single-word orphan.
