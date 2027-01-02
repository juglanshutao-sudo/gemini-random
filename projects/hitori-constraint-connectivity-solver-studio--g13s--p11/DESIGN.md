# DESIGN.md — Hitori Constraint & Connectivity Solver Studio

- **Aesthetic Direction**: Nikoli Ink-Stamp Number Grid Studio — crisp Japanese puzzle-book ivory paper, charcoal ink rules, sumi-shaded eliminated tiles, sage-green ink-stamp verification circles, and coral conflict indicators.
- **Exact `:root` Color Tokens**:
  - `--bg-paper: #F9F8F3` | `--surface-tile: #FFFFFF` | `--surface-panel: #F1EFE8`
  - `--border-grid: #C9C5B9` | `--border-strong: #1A1D21`
  - `--ink-charcoal: #1A1D21` | `--ink-muted: #52575F`
  - `--tile-sumi: #27272A` | `--tile-sumi-text: #D4D4D8`
  - `--stamp-sage: #15803D` | `--stamp-sage-bg: #ECFDF5`
  - `--alert-coral: #DC2626` | `--alert-coral-bg: #FEF2F2`
- **Typography Tokens**:
  - `--font-serif: Georgia, "Times New Roman", serif`
  - `--font-sans: system-ui, -apple-system, "Segoe UI", sans-serif` (tabular numerals on grid tiles)
  - `--font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`
- **Layout & Responsive Structure**:
  - Clean split into `index.html`, `style.css`, and `app.js` at project root.
  - Editorial masthead with angled ink stamp -> 2-column studio (square CSS Grid board left, puzzle selector + constraint checklist + status card right).
  - Stacks at `@media (max-width: 900px)` with fluid `aspect-ratio: 1 / 1` cells fitting cleanly at 390px.
- **Domain Signature Gesture**: Dual-mark sumi shading (left-click / Space) and sage-green verified circle stamping (right-click / Shift+click / C) with live 3-rule Nikoli checklist and forced-deduction hint engine.
- **Accessibility & Motion**: Full keyboard Arrow-key navigation, descriptive `aria-label` per tile, undo history stack, visible `:focus-visible` ink outlines, and `prefers-reduced-motion` support.
