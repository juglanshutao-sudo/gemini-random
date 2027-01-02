# DESIGN.md — Laser-Cavity Poincaré Attractor Scope

- **Aesthetic direction**: Precision optical-table bench instrument in matte black (`#0C0F14`) with phosphor lime-emerald (`#34D399`) phase-space filaments and ruby laser-cavity (`#F43F5E`) reference accents. No glows, no gradients, zero external CDNs.
- **Root Palette & Typography Tokens (`:root`)**:
  - `--bg-optical: #0c0f14`, `--bg-panel: #141922`, `--bg-panel-elev: #1a212d`, `--bg-canvas: #070a0f`
  - `--border-hairline: #263042`, `--border-strong: #394862`
  - `--text-primary: #e8eef5`, `--text-secondary: #9fb0c7`, `--text-muted: #7f92ab`
  - `--accent-emerald: #34d399`, `--accent-ruby: #f43f5e`, `--accent-amber: #fbbf24`
  - `--font-sans: "Inter", "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif`
  - `--font-mono: "JetBrains Mono", "IBM Plex Mono", "SFMono-Regular", ui-monospace, Menlo, Consolas, monospace`
- **Layout & Responsive Structure**: Single-column header + 3-tab map selector above an asymmetric 2-column grid (`minmax(0, 1fr) 330px` viewport + parameter rail). Collapses cleanly to 1 column at `@media (max-width: 900px)` with 2×2 telemetry strip and `aspect-ratio: 900 / 580` responsive canvas (zero horizontal overflow at 390px).
- **Domain Signature Gesture**: Optical-table crosshair reticle with live pointer `(x, y)` phase coordinates, Benettin tangent-vector Lyapunov `λ₁` readout, and cancellable progressive orbit sweep.
