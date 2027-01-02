# DESIGN.md — Gomoku Alpha-Beta Studio

- **Visual World**: Kaya Wood & Slate Goban Salon — calm tea-room parchment surround framing a warm, tactile 15x15 kaya wood board with sumi-ink and clamshell stones.
- **Signature Gesture**: Crimson last-move marker (`#b91c1c`) paired with nine traditional `hoshi` star points, margin coordinates (`A–O`, `1–15`), and a crimson winning line across five-in-a-row.
- **Palette Tokens (`:root`)**:
  - `--bg-parchment: #f4efe6` · `--bg-surface: #fbf8f3` · `--bg-surface-muted: #ebe3d4`
  - `--kaya-board: #e5c38a` · `--kaya-edge: #c49b58` · `--kaya-grid: #3b2a14`
  - `--ink-sumi: #1c1917` · `--ink-secondary: #575049` · `--ink-muted: #665d54`
  - `--stone-white: #fafaf7` · `--stone-white-rim: #cfc9bd`
  - `--marker-crimson: #b91c1c` · `--marker-crimson-soft: #991b1b`
  - `--border-rule: #d6cbb8` · `--border-strong: #b8a88d` · `--focus-ring: #b91c1c`
- **Typography Tokens**:
  - `--font-display: "Iowan Old Style", "Palatino Linotype", "Book Antiqua", Georgia, serif`
  - `--font-body: "Avenir Next", "Segoe UI", system-ui, -apple-system, sans-serif`
  - `--font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`
- **Layout & Responsive**: Two-column CSS Grid (`1.25fr / 0.75fr`) pairing the responsive square goban (`width: 100%; height: auto; aspect-ratio: 1 / 1`) with a compact telemetry/ledger sidebar; stacks to a single column below `900px` with zero horizontal overflow at `390px`.
- **Accessibility & Motion**: Instant `:focus-visible` crimson rings, live `role="status"` turn indicator, `tabular-nums` telemetry, `prefers-reduced-motion: reduce` fallback, zero external CDN dependencies.
