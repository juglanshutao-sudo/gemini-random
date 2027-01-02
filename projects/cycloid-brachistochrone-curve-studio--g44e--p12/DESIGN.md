# DESIGN.md — Cycloid Brachistochrone Plate

- **Aesthetic**: 17th-Century Bernoulli Brass & Slate Plate — antique parchment folio inspired by *Acta Eruditorum* (1696), classic serif typography, double-ruled engraved frame, iron-gall ink, oxidized verdigris cycloid, antique brass parabola, and burnished copper straight chord.
- **Surface Mode**: Read / Historical Physics Plate.
- **Color Tokens (`:root`)**:
  - `--bg: #F4EFE4` (antique parchment)
  - `--surface: #EAE2D1` (folio margin tray)
  - `--plate: #FCF9F2` (engraved print inner sheet)
  - `--border: #C4B9A3` / `--border-strong: #8F7D5B`
  - `--ink: #1F2421` (iron-gall ink) / `--ink-muted: #514C42`
  - `--verdigris: #2A7B6F` / `--verdigris-dark: #206157` (cycloid track & primary action)
  - `--brass: #8E6A1E` (parabola track)
  - `--copper: #B85D19` (straight chord track)
- **Typography**: `"Palatino Linotype", "Book Antiqua", Palatino, Georgia, serif` for headings and folio captions; `system-ui` for control labels; `ui-monospace` with `tabular-nums` for descent times and coordinates.
- **Layout & Responsive**: Two-column folio (`312px minmax(0, 1fr)`) capped at `1280px`; stacks cleanly at `@media (max-width: 900px)`.
- **Signature Gesture**: Double-ruled engraved plate border, coordinate grid with italic *A*/*B* endpoints, and exact descent-time delta ledger comparing parabola and straight chord against the cycloid.
- **Accessibility**: `:focus-visible` copper outlines, explicit `<label for>` associations, `aria-live="polite"` descent ledger, Reset button, `@media (prefers-reduced-motion: reduce)`.
- Grid rule token: `#DDD3BE` (`--grid-ink`).
