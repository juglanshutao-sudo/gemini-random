# DESIGN.md — Gosper Flowsnake Hexagonal Fractal Loom

- **Visual World**: Apiary Honeycomb & Gold-Foil Hexagonal Loom — deep beeswax obsidian canvas overlaid with a whisper-faint hexagonal drafting lattice and a luminous gold-foil space-filling curve.
- **Signature Gesture**: Burnished amber-to-gold progression ramp along the Peano-Gosper turtle path (`#d97706` → `#f5b841` → `#fde68a`) with anchored origin/terminal vertices and matching gold-on-obsidian vector SVG export.
- **Palette Tokens (`:root`)**:
  - `--bg-obsidian: #14120d` · `--bg-panel: #1d1a12` · `--bg-inset: #100e0a`
  - `--border-wax: #383020` · `--border-gold: #6e521e`
  - `--gold-foil: #f5b841` · `--gold-highlight: #fde68a` · `--amber-deep: #d97706`
  - `--cream-ink: #f6f1e5` · `--cream-muted: #c2b8a3` · `--cream-subtle: #a3977f`
  - `--focus-ring: #f5b841`
- **Typography Tokens**:
  - `--font-display: Georgia, "Palatino Linotype", "Book Antiqua", serif`
  - `--font-body: "Avenir Next", "Segoe UI", system-ui, -apple-system, sans-serif`
  - `--font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`
- **Layout & Responsive**: Asymmetric two-column grid (`310px` loom controls + `1fr` canvas stage); canvas uses `aspect-ratio: 840 / 620` with `width: 100%; height: auto`. Collapses to single-column below `900px` with zero overflow at `390px`.
- **Accessibility & Motion**: High-contrast cream-on-obsidian palette, explicit `<label for>` + `<output>` readouts, `:focus-visible` gold rings, Blob URL revocation after SVG download, `prefers-reduced-motion: reduce`, zero external CDN dependencies.
