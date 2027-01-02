# DESIGN.md — Mosaic (Fill-a-Pix) 4×4 Clue-Fill Puzzle Lab

## 1. Visual Diagnosis of Prior Version
- Identical `#0f172a` dark-blue template with clunky high-contrast white rounded rectangles (`border-radius: 8px`) and generic `#0284c7` blue buttons.
- Missing `<meta name="viewport">`, causing desktop zoom-out on `390px` mobile screens.
- Poor game UX: hovering a clue did not reveal its 3×3 neighborhood; satisfied vs violated clues had no per-cell visual feedback; no mark-empty (`×`) state or undo button; unsatisfied status printed in bright green (`#34d399`).

## 2. Three Substantially Distinct Upgrade Directions Considered
1. **Japanese Washi Paper & Sumi-Ink Woodblock Puzzle Desk (Selected)**: Sunlit warm paper (`#f5f1e8`), crisp sumi-ink (`#1c1a17`) grid rules, editorial serif title, tactile ink-stamped filled cells (`#1c1a17`), subtle pencil-cross empty marks (`×`), jade-moss (`#246a49`) satisfied clue dots, cinnabar-vermilion (`#c23b2b`) over-count warnings, and live 3×3 neighborhood spotlight on hover/focus.
   - *Why chosen*: Logic puzzles like Fill-a-Pix / Nikoli puzzles belong on tactile paper-and-ink surfaces; daylight polarity completely breaks the dark-mode AI template and dramatically improves readability.
2. **Retro Pixel-Art Game Boy Cartridge**: 4-shade olive LCD palette with chunky pixel borders.
   - *Why rejected*: Low contrast for 8+ dense clue numbers inside a 4×4 grid.
3. **Minimalist Swiss Monochrome Grid**: Pure `#ffffff` / `#000000` with hairline borders and zero warm tone.
   - *Why rejected*: Feels clinical compared to a tactile puzzle book; lacks warm visual hierarchy between satisfied, pending, and violated clues.

## 3. Design Tokens & Craft Rules
- **Palette**: `--paper: #f5f1e8`, `--board-bg: #ebe5d8`, `--cell-bg: #fcfaf5`, `--ink: #1c1a17`, `--ink-soft: #635d53`, `--jade: #246a49`, `--vermilion: #c23b2b`.
- **Typography**: Editorial serif (`Georgia, "Songti SC", "Noto Serif CJK SC", serif`) for the puzzle title & clue numerals; clean sans-serif for controls & status.
- **Layout**: Centered editorial puzzle sheet (`max-width: 820px`) with two-column desktop split (tactile 4×4 woodblock board left, compact rule/progress/control column right) collapsing cleanly at `<= 760px` (`390px` mobile verified, `>= 68px` tap targets).
- **Preserved Contracts**: Exact `PUZZLES` (`MS-1`, `MS-2`) clues verified by `verify_mosaic.py` (`2^16` exhaustive unique solutions), `checkBoard()`, `load(i)`, `reset()`, `#grid`, `#st`, 100% offline.
