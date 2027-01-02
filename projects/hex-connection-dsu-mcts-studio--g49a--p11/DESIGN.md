# DESIGN.md — Bauhaus Ceramic Hexagonal Board Studio

- **Aesthetic direction**: Gallery-bright Bauhaus tabletop studio on warm alabaster (`#F6F4EE`) with crisp white ceramic framing, graphite ink (`#1B1E23`), terracotta-red Player 1 (`#C83E2B`), and cobalt-blue Player 2 (`#1D4ED8`). Geometric zero-radius drafting cards, no glows, zero external CDNs.
- **Root Palette & Typography Tokens (`:root`)**:
  - `--bg-alabaster: #f6f4ee`, `--bg-surface: #ffffff`, `--bg-tile: #ece8df`
  - `--border-draft: #d5cfc3`, `--border-strong: #1b1e23`
  - `--ink-primary: #1b1e23`, `--ink-secondary: #4b525c`, `--ink-muted: #666e7a`
  - `--red-player: #c83e2b`, `--blue-player: #1d4ed8`
  - `--font-sans: "Helvetica Neue", "Inter", "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`
  - `--font-mono: "IBM Plex Mono", "JetBrains Mono", "SFMono-Regular", ui-monospace, Menlo, monospace`
- **Layout & Responsive Structure**: Two-column split (`minmax(0, 1.45fr) minmax(290px, 0.8fr)`) placing the 7×7 hex board stage beside the DSU & MCTS telemetry rail. Stacks cleanly below `900px` with responsive `aspect-ratio: 600 / 440` canvas and scaled DPR rendering (no fixed inline `canvas.style.height`).
- **Domain Signature Gesture**: Terracotta/cobalt virtual border rails, Disjoint Set Union (DSU) live connected-component & bridge status readout, winning path highlight, move ledger (`A1–G7`), and selectable Light MCTS vs. Center Heuristic AI.
