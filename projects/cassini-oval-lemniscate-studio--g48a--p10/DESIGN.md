# Design System — Cassini Oval & Lemniscate Astronomical Plate

## Aesthetic Direction
**Baroque Astronomical Plate (Cassini 1680)**: Antique engraving parchment (`#F9F5EB`), deep burgundy quartic loci (`#881337`), slate coordinate reticle (`#334155`), and gilded focal markers (`#8A5A12`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#F9F5EB`
- `--surface`: `#FFFDF9`
- `--ink`: `#1F1A17` (16.5:1 on `#FFFDF9`)
- `--muted`: `#594E46` (7.5:1 on `#FFFDF9`)
- `--burgundy`: `#881337` (9.6:1 on `#FFFDF9`, white text 9.6:1)

## Layout Architecture
Centered quartic locus plate showing $|z - a|\cdot|z + a| = b^2$ with family contours, paired with a bottom parameter deck ($b/a$ ratio slider smoothly sweeping through Twin Ovals $b < a$, Bernoulli Lemniscate $b = a$, Peanut $a < b < \sqrt{2}a$, and Convex Oval $b \ge \sqrt{2}a$).
