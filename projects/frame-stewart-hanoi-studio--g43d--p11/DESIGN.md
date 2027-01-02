# DESIGN.md — Frame-Stewart Hanoi Studio

- **Aesthetic Direction**: Rosewood & Brass Temple Puzzle Table — warm sand ivory ground, serif ledger headings, brass-turned pegs, and graduated lacquered discs.
- **Exact `:root` Palette Tokens**:
  - `--bg: #F7F2E8` | `--surface: #EFE8DA` | `--surface-elevated: #FBF8F1`
  - `--border: #D6CBB8` | `--border-strong: #B5A48B`
  - `--ink: #261C15` | `--ink-muted: #5F4D3E`
  - `--rosewood: #5E2C22` | `--rosewood-deep: #3E1B15`
  - `--brass: #B08943` | `--brass-light: #D4B46A`
  - `--terracotta: #B84C2C` | `--ochre: #C28A22` | `--teal: #236B68` | `--focus: #236B68`
- **Typography**: System serif (`Georgia, "Iowan Old Style", "Palatino Linotype"`) for headings; `system-ui` for controls; `ui-monospace` with `tabular-nums` for the DP optimality ledger and KPI readouts.
- **Layout & Responsive Structure**: Two-column desktop workspace (`1.85fr` canvas stage + `1fr` interactive DP ledger) collapsing cleanly to a single column below `900px`; fluid canvas `aspect-ratio: 840 / 400` with `overflow-x: clip` and zero horizontal overflow at `390px`.
- **Accessibility & Motion**: High-contrast walnut-on-ivory palette (WCAG AA+), `:focus-visible` teal rings, `aria-live="polite"` status ledger, keyboard shortcuts (`Space`, `→`, `R`), and `@media (prefers-reduced-motion: reduce)` support with cleanly cancelled `requestAnimationFrame` IDs.
- **Domain Signature Gesture**: Interactive DP Optimality Ledger (`n = 1..12`) that lets learners click any row to jump directly to that disc count and observe the Frame-Stewart split `k*` and savings versus classical 3-peg Hanoi.
