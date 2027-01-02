# DESIGN.md — Gray-Scott Reaction-Diffusion Studio

- **Visual World**: Marine Biomorph & Coral Petri Dish Lab — abyssal microscope dark viewport with sterile steel instrumentation, bioluminescent reef cyan, and sea-coral magenta morphogenesis crests.
- **Signature Gesture**: `ImageData`-backed marine colormap (`#091118` → `#0e4f66` → `#22d3ee` → `#f472b6`) paired with interactive `F`/`k` phase-diagram preset swatches and click-drag reagent seeding.
- **Palette Tokens (`:root`)**:
  - `--bg-abyss: #091118` · `--bg-panel: #0f1a24` · `--bg-inset: #060c11`
  - `--border-steel: #243847` · `--border-bright: #3c586e`
  - `--reef-cyan: #22d3ee` · `--coral-magenta: #f472b6`
  - `--lab-steel: #cbd5e1` · `--lab-muted: #8fa3b5`
  - `--ink-primary: #ecf3f8` · `--ink-dark: #061017` · `--focus-ring: #22d3ee`
- **Typography Tokens**:
  - `--font-body: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif`
  - `--font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace`
- **Layout & Responsive**: Two-column lab workbench (`1.15fr / 0.85fr`) with responsive square petri canvas (`width: 100%; height: auto; aspect-ratio: 1 / 1`); stacks cleanly below `900px` with zero horizontal overflow at `390px`.
- **Accessibility & Motion**: Single tracked `requestAnimationFrame` loop cancelled on pause/unload, `:focus-visible` cyan rings, `aria-pressed` state on swatches, `role="status"` live indicator, `prefers-reduced-motion: reduce`, zero external CDN dependencies.
