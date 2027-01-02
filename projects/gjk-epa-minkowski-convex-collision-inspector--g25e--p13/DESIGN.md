# DESIGN.md — GJK + EPA Minkowski Convex Collision Inspector

- **Aesthetic Direction**: CAD Physics-Engine Collision & Penetration Inspector — light blueprint technical grid, emerald vs. cobalt convex hulls, amber GJK simplex, and signal-red EPA Minimum Translation Vector arrowheads.
- **Exact `:root` Palette Tokens**:
  - `--bg: #F3F5F8` | `--surface: #FFFFFF` | `--surface-tint: #F8FAFC`
  - `--border: #CBD5E1` | `--border-strong: #94A3B8`
  - `--ink: #111827` | `--ink-muted: #4B5563`
  - `--shape-a: #059669` | `--shape-b: #2563EB`
  - `--epa-red: #DC2626` | `--epa-soft: #FEE2E2`
  - `--ok-soft: #D1FAE5` | `--ok-ink: #065F46` | `--simplex-amber: #B45309`
  - `--grid-minor: #E5E9F0` | `--grid-axis: #94A3B8`
- **Typography**: `system-ui` for primary headings and controls; `ui-monospace` with `tabular-nums` for spec lines, degree readouts, badges, and EPA MTV telemetry.
- **Layout & Responsive Structure**: Dual side-by-side blueprint viewports (`World Space` + `Minkowski Difference A ⊖ B`) collapsing to a single stack below `900px`, using `aspect-ratio: 480 / 420` CSS sizing and scaled pointer coordinates (`touch-action: none`) for mobile dragging at `390px`.
- **Accessibility & Motion**: High-contrast light engineering ground, `:focus-visible` cobalt ring, `aria-live="polite"` hit badge and telemetry readout, explicit `Reset Pose` button, and `@media (prefers-reduced-motion: reduce)`.
- **Domain Signature Gesture**: Synchronized dual-viewport EPA penetration vector rendering with directional arrowheads in both World Space (separating Polygon A) and Minkowski Space (origin to closest hull facet).
