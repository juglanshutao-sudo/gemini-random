# DESIGN.md — Clifford Strange Attractor Density Studio

- **Aesthetic Direction**: Japanese Sumi-e Indigo Print Gallery — archival folio plate presenting the Clifford attractor as a woodblock/ink density print on warm handmade washi paper.
- **Color Tokens (`:root`)**:
  - `--washi: #F5F1E8`, `--washi-card: #FAF7F1`, `--washi-plate: #F2EDE2`
  - `--border: #D4CBB9`, `--border-ink: #A89F8D`
  - `--sumi: #1A1D24`, `--sumi-muted: #4E535D`
  - `--indigo: #1E3A5F`, `--indigo-soft: #2D5382`, `--vermilion: #C84B31`
- **Typography**: Editorial serif display stack (`"Iowan Old Style", "Palatino Linotype", "Book Antiqua", Georgia, serif`) for the folio title and italic colophon; monospace (`"IBM Plex Mono", ui-monospace`) for equations and parameter metadata.
- **Layout & Responsiveness**: Centered exhibition folio (`max-width: 720px`) with generous print-plate margins. Gracefully scales down below `900px` and stacks header/caption/footer cleanly below `480px` with `overflow-x: clip`.
- **Accessibility & Motion**: Full `aria-label` on canvas and button, `:focus-visible` vermilion outline, AA+ contrast on warm paper (`#1A1D24` / `#4E535D` on `#FAF7F1`), and `@media (prefers-reduced-motion: reduce)` removing button transition and seal tilt.
- **Signature Gesture**: Two-stage log-density histogram ink ramp blending warm washi (`#F5F1E8`) through Prussian indigo (`#1E3A5F`) into deep sumi (`#1A1D24`), signed with a vermilion square hanko seal (`G50 P13`).
