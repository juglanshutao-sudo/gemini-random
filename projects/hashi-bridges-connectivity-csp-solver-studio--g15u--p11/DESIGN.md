# Design Direction — Hashi Archipelago Bridge-Chart Studio

- **Aesthetic**: Nautical Archipelago Bridge-Chart Studio — sea-chart vellum ground, maritime navy typography, cerulean ocean bridge strokes, and satisfied emerald island markers.
- **Palette (`:root`)**:
  - `--bg`: `#F2F6F8` (sea-chart vellum)
  - `--surface`: `#FFFFFF` (puzzle console & chart board)
  - `--chart-sea`: `#E6F0F5` (survey chart water)
  - `--navy`: `#132A40` (maritime navy ink & coastal borders)
  - `--muted`: `#475569` (labels, WCAG AA >= 4.5:1)
  - `--cerulean`: `#0284C7` / `--cerulean-dark`: `#0369A1` (bridges & primary action)
  - `--emerald`: `#047857` / `--emerald-soft`: `#ECFDF5` (satisfied island degree state)
  - `--crimson`: `#B91C1C` / `--crimson-soft`: `#FEF2F2` (overloaded island & crossing violation state)
  - `--border`: `#C5D5E0` / `--border-strong`: `#9BB2C4`
- **Typography**: System neo-grotesque UI (`system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`) paired with monospace survey metrics.
- **Layout & Responsive**: Two-column CSS Grid (fluid console + `460px` square chart board with `aspect-ratio: 1 / 1`). Stacks below `900px` with chart on top; scaled pointer hit-testing works accurately at `390px`.
- **Signature Interaction**: Hover-highlighted nautical channel between aligned islands that cycles `0 / 1 / 2` bridges on click, backed by live crossing detection and BFS connectivity validation.
