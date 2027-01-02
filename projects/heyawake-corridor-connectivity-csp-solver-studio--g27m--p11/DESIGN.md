# DESIGN.md — Tatami Shoji-Room Architectural Puzzle Ledger

- **Aesthetic direction**: Architectural drafting ledger inspired by warm shoji paper (`#F7F5EE`), sumi-ink timber (`#1C1917`), cedar room-border beams (`#92400E`), and soft moss verification (`#15803D`). Serif display headings paired with crisp monospace telemetry; zero external CDNs.
- **Root Palette & Typography Tokens (`:root`)**:
  - `--bg-shoji: #f7f5ee`, `--bg-card: #fffdf8`, `--bg-tatami: #efece1`
  - `--ink-sumi: #1c1917`, `--ink-secondary: #4d463f`, `--ink-muted: #6b6259`
  - `--border-shoji: #d6cfc2`, `--accent-cedar: #92400e`, `--accent-moss: #15803d`, `--accent-rust: #b91c1c`
  - `--font-serif: "Iowan Old Style", "Palatino Linotype", "Book Antiqua", Georgia, serif`
  - `--font-sans: "Inter", "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif`
  - `--font-mono: "IBM Plex Mono", "JetBrains Mono", "SFMono-Regular", ui-monospace, Menlo, monospace`
- **Layout & Responsive Structure**: Two-column folio layout (`minmax(0, 1.15fr) minmax(280px, 0.85fr)`) pairing the 4×4 Heyawake board with the Room Count Ledger, Global Axiom Checks, and Corridor Telemetry. Collapses cleanly below `900px` with responsive `aspect-ratio: 1 / 1` canvas and DPR scaling.
- **Domain Signature Gesture**: Live per-room `cnt / clue` verification pills, dashed conflict markers between orthogonally adjacent black tiles, BFS white-corridor reachability readout, and single-cell CSP hint disclosure.
