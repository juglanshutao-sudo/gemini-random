# DESIGN.md — Futoshiki Inequality Latin CSP Solver Studio

- **Aesthetic Direction**: Minimalist Kyoto Newspaper Inequality Grid — crisp newsprint paper, double-rule masthead, serif digits, vermilion inequality glyphs, and slate-blue solver deductions.
- **Exact `:root` Palette Tokens**:
  - `--bg: #F9F7F2` | `--paper: #FFFDF8` | `--ink: #1F2937` | `--ink-muted: #525C68`
  - `--rule: #CBD0D6` | `--rule-strong: #1F2937`
  - `--vermilion: #DC2626` | `--vermilion-soft: #FEF2F2`
  - `--slate-blue: #1D4ED8` | `--slate-blue-soft: #EFF6FF`
  - `--ok-green: #15803D` | `--ok-soft: #F0FDF4`
- **Typography**: Editorial serif (`Georgia, "Times New Roman", "Yu Mincho"`) for title, deck, and grid numerals; `system-ui` for controls and inequality glyphs; `ui-monospace` with `tabular-nums` for solver telemetry.
- **Layout & Responsive Structure**: Two-column editorial spread (`1.2fr` puzzle board + `0.85fr` control/telemetry column) collapsing below `900px`, shrinking cell tracks to `46px / 20px` below `460px` so the 5×5 grid fits within `390px` with zero horizontal overflow.
- **Accessibility & Motion**: Clean HTML/CSS/JS separation (`index.html`, `style.css`, `app.js`), `role="grid"` / `aria-label` per cell, `:focus-visible` slate-blue ring, arrow-key cell traversal, `aria-live="polite"` status box, and `@media (prefers-reduced-motion: reduce)`.
- **Domain Signature Gesture**: Clear visual provenance distinguishing printed charcoal givens, slate-blue AC-3 + MRV solver deductions, and vermilion violation highlights across cells and inequality operators.
