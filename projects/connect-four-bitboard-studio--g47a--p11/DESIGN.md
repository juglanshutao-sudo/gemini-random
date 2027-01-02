# DESIGN.md — Connect Four 64-Bit Bitboard Studio

- **Aesthetic Direction**: Mid-Century Bauhaus Parlor Tabletop — warm birch surfaces, hard-edged geometric frames, matte cobalt rack, and bold terracotta/marigold discs.
- **Color Tokens (`:root`)**:
  - `--birch: #F6F2EA`, `--birch-card: #FFFDF8`, `--birch-inset: #EDE6D9`, `--border: #CFC5B4`
  - `--ink: #1F2429`, `--ink-muted: #525B64`
  - `--cobalt: #1D4E89`, `--cobalt-deep: #153966`
  - `--terracotta: #D1493E`, `--terracotta-dark: #B5392F`, `--marigold: #E9B44C`
- **Typography**: Bold geometric sans (`"Futura", "Avenir Next", "Montserrat", system-ui`) for headings, buttons, and player chips; monospace (`"IBM Plex Mono", ui-monospace`) for depth readout and status box.
- **Layout & Responsiveness**: Asymmetric tabletop grid (`minmax(260px, 310px)` control card + flexible board canvas). Reflows cleanly to a single column below `900px` with responsive button grid and `overflow-x: clip`.
- **Accessibility & Motion**: Explicit `<label for="depthSlider">`, `aria-live="polite"` match status, `:focus-visible` marigold ring, high-contrast ink borders, and `@media (prefers-reduced-motion: reduce)` removing button hover lift/transition.
- **Signature Gesture**: Tactile drop-column highlight with a floating terracotta preview disc hovering above the active column on the matte cobalt rack, plus concentric inner ring relief on placed discs.
