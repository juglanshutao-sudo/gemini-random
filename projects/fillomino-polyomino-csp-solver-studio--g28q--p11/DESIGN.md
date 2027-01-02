# Design — Fillomino Polyomino CSP Solver Studio

- **Aesthetic Direction**: Japanese Logic Magazine Nikoli Paper Grid (editorial print spread, crisp borders, high-contrast printed numerals).
- **Palette Tokens (`:root`)**:
  - `--paper-bg: #FAF9F6`, `--paper-card: #FFFFFF`, `--paper-tint: #F2F0EA`
  - `--sumi-ink: #1C1917`, `--ink-muted: #57534E`
  - `--rule-light: #D6D3D1`, `--rule-heavy: #1C1917`
  - `--accent-seal: #B91C1C` (editorial seal & focus ring), `--accent-valid: #166534` (solved banner)
  - Region washes: `--fill-0: #FFFFFF`, `--fill-1: #E0F2FE`, `--fill-2: #DCFCE7`, `--fill-3: #FEF3C7`, `--fill-4: #FCE7F3`, `--fill-5: #EDE9FE`, `--fill-6: #FFEDD5`
- **Typography**: Editorial serif masthead (`Georgia`, `Times New Roman`, `Hiragino Mincho ProN`), crisp sans numerals (`system-ui`, `Helvetica Neue`), tabular monospace tags (`ui-monospace`, `Menlo`).
- **Layout & Responsive**: Centered `820px` magazine sheet with issue header, side-by-side `4×4` grid and rules/legend column; stacks cleanly into a single column under `900px` with `overflow-x: clip`.
- **Signature Gesture**: Dynamically computed thick-thin Nikoli polyomino borders (`2.5px` sumi boundary between differing regions, dashed hairline within a region), corner-dot locked clues, and full keyboard entry (`1`–`6`, `0`/`Backspace`).
