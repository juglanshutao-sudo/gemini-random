# DESIGN.md — Myers vs Patience Diff Visualizer (`--g6f4--p13`)

## 1. Baseline Audit & Defects
- **Original UI**: 14-line `index.html` dumping `JSON.stringify({ myers, patience }, null, 2)` into a `<pre>` block. No editable text panes, no color-coded diff gutters, no side-by-side algorithm comparison, and no presets demonstrating where Patience diverges from Myers.
- **Core Preservation Contract**: Must load `src/diff_engine.js` (`myersDiff`, `patienceDiff`) unchanged so `tests/test_diff_engine.js` passes without modification.

## 2. Three Contrasting Design Directions
1. **High-Contrast Porcelain Code Proofing Desk (Selected)**: Crisp light proofing surface (`#fbfbfc`), deep slate ink (`#0f172a`), semantic emerald insertions (`#ecfdf5` / `#065f46`), rose deletions (`#fff1f2` / `#9f1239`), and amber badge indicators for hunk counts. Maximizes scannability for comparing two diff algorithms simultaneously.
2. **Dark IDE Split**: Midnight charcoal with bright syntax colors. Commonplace and lower contrast for side-by-side algorithmic proofreading.
3. **Editorial Redline Paper**: Serif strikethrough prose view. Poor fit for indented source code lines.

## 3. Design System Tokens
- **Palette**: Porcelain Ground `#fbfbfc`, Card Surface `#ffffff`, Border `#e2e8f0`, Slate Ink `#0f172a`, Muted `#475569`, Add Surface `#ecfdf5`, Add Ink `#065f46`, Del Surface `#fff1f2`, Del Ink `#9f1239`, Anchor Accent `#b45309`.
- **Typography**: Clean technical sans (`'Segoe UI', system-ui, sans-serif`) for controls; crisp monospace (`ui-monospace, SFMono-Regular, Menlo, monospace`) for editors and diff lines with `tabular-nums` line gutters.
- **Layout**: Desktop `1440px` displays dual live code editors above dual side-by-side Myers vs Patience diff panes; `390px` stacks editors and provides a clean mobile algorithm switcher tab bar.
