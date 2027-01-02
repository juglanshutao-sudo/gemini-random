# DESIGN.md — Half-Plane Intersection & Convex Kernel Inspector

- **Visual World**: Architectural Drafting Convex-Kernel Table — crisp drafting vellum sheet with technical charcoal ink, cobalt half-plane normal arrows, and a hatched emerald visibility kernel.
- **Signature Gesture**: Toggleable inward cobalt half-plane normals (`#1d4ed8`) paired with a 45°-hatched emerald convex kernel (`#059669`) and a live vertex coordinate-ledger inspector.
- **Palette Tokens (`:root`)**:
  - `--bg-vellum: #f5f6f2` · `--bg-sheet: #fcfdf9` · `--bg-band: #eaede5`
  - `--ink-charcoal: #181e24` · `--ink-secondary: #4a5562` · `--ink-muted: #5d6976`
  - `--cobalt-normal: #1d4ed8` · `--emerald-kernel: #059669` · `--emerald-deep: #047857`
  - `--crimson-empty: #b91c1c` · `--border-rule: #cfd5c9` · `--border-strong: #9fa99b`
  - `--focus-ring: #1d4ed8`
- **Typography Tokens**:
  - `--font-display: "Helvetica Neue", "Segoe UI", system-ui, -apple-system, sans-serif`
  - `--font-body: "Helvetica Neue", "Segoe UI", system-ui, -apple-system, sans-serif`
  - `--font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`
- **Layout & Responsive**: Two-column drafting table (`1.45fr / 0.65fr`) with responsive canvas (`width: 100%; height: auto; aspect-ratio: 760 / 480`) and sticky-header coordinate table; stacks cleanly below `900px` with zero overflow at `390px`.
- **Accessibility & Motion**: Instant `:focus-visible` cobalt rings, `aria-pressed` preset toggles, `role="status"` feasibility stamp, pointer capture dragging with bounds clamping, `prefers-reduced-motion: reduce`, zero external CDN dependencies.
