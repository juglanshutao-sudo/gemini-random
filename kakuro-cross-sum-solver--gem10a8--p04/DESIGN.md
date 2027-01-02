# DESIGN.md — Kakuro Cross-Sums Puzzle & Bitmask Backtracking Solver

## 1. Aesthetic Direction & Differentiation
- **Chosen World**: Nikoli Newspaper Print Puzzle Folio
- **Skills Applied**: `antigravity-designer` (`46667ef`), `frontend-design` (`719bc4d`), `web-design-engineer` (`bd5d426`), `impeccable` (`a4c4862`).

## 2. Explored Design Directions (>=3)
- 1. **Nikoli Print Puzzle Folio (Selected)**: Newsprint `#f7f4ec`, double-rule serif masthead, crisp slate diagonal clue triangles with high-contrast ivory/gold numerals, offset print shadow.
- 2. **Dark Neon Grid**: Slate-900 with cyan accent buttons (rejected as generic dark template).
- 3. **Minimalist Mobile App**: Rounded pastel bubbles (rejected—loses crisp puzzle-grid legibility).

## 3. Concrete Craft & Layout Decisions
- Restyled into an authentic print-editorial newspaper puzzle column with double-rule masthead and sharp 1px ink borders.
- Upgraded diagonal clue contrast (ivory across + warm gold down on `#2a2e35`) and responsive cell sizing (68px desktop / 56px mobile).
- Preserved exact bitmask DFS solver (8 nodes for 4x4 unique solution) and full keyboard/numeric input validation.

## 4. Verification Gate
- `design_kit.py audit index.html`: 0 errors.
- Real headless Chromium screenshots captured in `polish_evidence/` (`before_1440.png`, `before_390.png`, `after_1440.png`, `after_390.png`).
- Zero horizontal overflow at `1440x900` and `390x844`; zero console `SEVERE` errors; all interactive functional regression checks PASS.
## Round-3 Blind Critic Remediation
- Shortened `<select>` puzzle labels and added a custom SVG chevron with `36px` right padding + ellipsis so mobile dropdown text never clips.
- Applied `text-wrap: balance` and mobile title sizing to remove the single-word orphan on 390px viewports.
- Increased mobile outer horizontal padding (`18px`) and tightened the offset card shadow so the right edge has generous breathing room.
