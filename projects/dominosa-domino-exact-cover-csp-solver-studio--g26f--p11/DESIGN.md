# DESIGN.md — Dominosa Puzzle Desk

- **Aesthetic**: Ivory & Ebony Newspaper Puzzle Desk (classic broadsheet double-rule masthead, quiet newsprint warmth, sharp typographic hierarchy).
- **Palette (`:root`)**:
  - `--bg: #FBF8F1` (newsprint ivory) / `--paper: #FFFEFB` / `--paper-tint: #F3EEE2`
  - `--ink: #18181B` / `--ink-muted: #52525B`
  - `--rule: #D6CFC2` / `--rule-dark: #18181B`
  - `--green: #1E6B52` (confirmed domino tiles)
  - `--terracotta: #C2410C` (duplicate-pair conflicts)
- **Typography**: Editorial serif (`Georgia, "Times New Roman", serif`) for masthead, section heads, and grid numerals; system sans for controls; `ui-monospace` with `tabular-nums` for status and pair chips.
- **Layout & Responsive**: Broadsheet layout (`minmax(0, 1fr) 292px`) pairing the canvas grid with order/solver controls and the pair ledger; stacks seamlessly below `900px` with `overflow-x: clip`.
- **Domain Signature Gesture**: Live **Domino Pair Ledger** tracking every unordered pair (`0–0` to `N–N`) in real time alongside subtle dashed hover previews over adjacent grid seams.
- **Accessibility & Offline**: 100% offline with zero external fonts or CDNs; explicit `<label for>`, `aria-live` status plate, `:focus-visible` forest-green outline, and reduced-motion fallback.
