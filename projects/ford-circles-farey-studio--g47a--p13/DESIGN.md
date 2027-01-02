# Design Note — Ford Circles & Farey Compendium

- **Aesthetic direction:** Number-theory copperplate & fraction compendium. Warm archival parchment ground, iron-ink rules, classical serif display title, and restrained cerulean/bronze ink hierarchy.
- **Color tokens (`:root`):**
  - `--parchment: #F6F1E7` (archival parchment)
  - `--plate: #FCF9F2` (copperplate sheet)
  - `--ink: #1D232A` (iron ink)
  - `--muted: #4F5965` (annotations & labels)
  - `--rule: #CFC5B4` (linen divider)
  - `--rule-strong: #9C8E79` (plate border)
  - `--cerulean: #1D4ED8` (tangency circles & active controls)
  - `--bronze: #A16207` (burnished bronze order-N mediants)
- **Typography:** Georgia / Palatino serif for the compendium title and engraved fraction numerals; system sans for UI controls; tabular monospace for the Farey ledger and unimodular determinant inspector.
- **Layout & responsive:** 310px left ledger + responsive 16:10 copperplate canvas and scrollable Farey sequence strip; stacks vertically at `<= 900px` with the plate promoted first and `4 / 3` mobile aspect ratio.
- **Domain signature gesture:** Hover or tap any Ford circle to inspect its exact radius `1/(2q²)`, left/right Farey neighbors, mediant `(p₁+p₂)/(q₁+q₂)`, and unimodular check `|p₁q₂ − p₂q₁| = 1`, while burnished bronze highlights the newest order-`N` mediants.
- **Accessibility & motion:** High-contrast archival ink on parchment, `:focus-visible` cerulean rings, `aria-live` fraction inspector, and `prefers-reduced-motion` support.
