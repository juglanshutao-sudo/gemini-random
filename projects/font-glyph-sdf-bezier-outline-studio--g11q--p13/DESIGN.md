# Design Note — Foundry Bezier & SDF Specimen Bench

- **Aesthetic direction:** Swiss type-foundry specimen bench with crisp typographic rules, flat high-contrast surfaces, zero ornamental shadows, and surgical color coding for vector geometry vs. distance field.
- **Color tokens (`:root`):**
  - `--paper: #FBFBF9` (type-specimen paper)
  - `--surface: #FFFFFF` (specimen plate)
  - `--ink: #111315` (foundry jet)
  - `--muted: #525860` (metric annotations)
  - `--rule: #D6D3CD` (hairline divider)
  - `--rule-strong: #9CA3AF` (secondary separator)
  - `--handle: #C026D3` (magenta Bézier handles)
  - `--sdf: #2563EB` (cobalt SDF iso-contours)
- **Typography:** Helvetica Neue / system grotesque for specimen display and controls; tabular monospace for coordinates, signed distances, and metric labels.
- **Layout & responsive:** Two-column specimen plate + 310px inspector bound by 2px jet top rules; stacks cleanly to 1 column at `<= 900px` with square `aspect-ratio: 1 / 1` canvas sizing.
- **Domain signature gesture:** Directly drag magenta off-curve Bézier handles or square on-curve anchors on the specimen plate to recompute exact cobalt SDF iso-contours from `computeGlyphSDF` in real time.
- **Accessibility & motion:** High-contrast paper/ink hierarchy, `:focus-visible` magenta rings, `aria-pressed` glyph and mode selectors, and `prefers-reduced-motion` compliance.
