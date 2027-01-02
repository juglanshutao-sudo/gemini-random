# Design Direction — Harmonograph Guilloché Pendulum Loom

- **Aesthetic**: Victorian Brass Pendulum Guilloché Engravings — archival cotton-rag ground, burnished brass dial accents, fine copperplate Prussian hairline strokes, and classic serif plate typography.
- **Palette (`:root`)**:
  - `--bg`: `#F8F4EC` (archival cotton rag)
  - `--panel`: `#EFE8DA` (instrument cabinet paper)
  - `--plate`: `#FFFDF8` (engraving plate surface)
  - `--ink`: `#231D18` (sepia-iron ink)
  - `--muted`: `#5C5147` (secondary caption text, WCAG AA >= 4.5:1)
  - `--brass`: `#A16207` / `--brass-dark`: `#854D0E` (burnished brass dials & primary button)
  - `--copper`: `#1E3A5F` (fine copperplate hairline stroke & focus ring)
  - `--border`: `#D4C8B5` / `--border-strong`: `#B9A88F`
- **Typography**: Classic serif display (`Georgia, "Palatino Linotype", "Book Antiqua", Palatino, serif`) paired with crisp UI sans and monospace dial readouts.
- **Layout & Responsive**: Two-column CSS Grid (`320px` brass dial rail + centered engraving plate with `aspect-ratio: 1 / 1`). Stacks cleanly below `900px` with plate first; zero horizontal overflow at `390px`.
- **Signature Interaction**: Animated guilloché pen trace across a calibrated copperplate circle with selectable engraving inks (Copperplate Prussian, Sepia-Iron, Burnished Brass) and clean SVG export.
