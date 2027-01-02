# Design System — Ulam & Sacks Prime Spiral Observatory

## Aesthetic Direction
**Deep Midnight Astronomy Star-Chart**: Celestial indigo sky (`#0A1120`), starlight white primes (`#F1F5F9`), amber-gold Euler polynomial `n² + n + 41` constellation (`#F5B942`), and pale cyan coordinate rings (`#38BDF8`).

## Color Tokens & Contrast (WCAG AA >= 4.5:1)
- `--bg`: `#0A1120`
- `--surface`: `#111B30`
- `--ink`: `#F1F5F9` (16.5:1 on `#111B30`)
- `--muted`: `#A8B7CE` (8.5:1 on `#111B30`)
- `--cyan`: `#38BDF8` (8.9:1 on `#111B30`, dark text `#08111F` 9.8:1)
- `--euler`: `#F5B942` (10.7:1 on `#111B30`)

## Layout Architecture
Top astronomical control strip (Spiral Mode: Ulam Square vs Sacks Archimedean, Max N slider 500–25,000, Highlight Euler `n²+n+41` toggle) above a centered star-chart canvas and bottom prime-density telemetry bar comparing observed $\pi(N)$ against $N / \ln N$.
