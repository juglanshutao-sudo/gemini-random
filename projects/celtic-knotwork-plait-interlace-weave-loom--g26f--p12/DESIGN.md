# Design System — Celtic Knotwork Interlace Weave Loom

## Aesthetic Direction
**Insular Illuminated Manuscript Loom**: Warm vellum folio (`#F5EFE2`), Book-of-Kells moss emerald ribbon (`#166534`), burnished manuscript gold trim (`#92400E`), and iron-gall ink (`#1E1B18`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F5EFE2`
- `--surface`: `#FFFDF8`
- `--ink`: `#1E1B18` (16.5:1 on `#FFFDF8`)
- `--muted`: `#574D43` (7.7:1 on `#FFFDF8`)
- `--moss`: `#166534` (7.1:1 on `#FFFDF8`, white text 7.1:1)
- `--gold`: `#92400E` (6.8:1 on `#FFFDF8`)

## Layout Architecture
Top loom control bar (Columns $m$, Rows $n$, Strand Width slider, Palette selector) above a centered illuminated knotwork canvas rendering alternating over/under plait crossings with live Eulerian strand-component count $\gcd(m, n)$ and crossing count readout.
