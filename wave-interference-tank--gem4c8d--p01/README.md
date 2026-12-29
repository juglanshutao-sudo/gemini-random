# Wave Interference Ripple Tank (`wave-interference-tank--gem4c8d--p01`)

- **Batch**: `20261230-gem-4c8d` | **Slot**: `P01` | **Category**: `A` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html` | **Independent Reviews**: `1`

## Overview

Real-time 2D FDTD damped wave equation ripple tank with double-slit, two-source, phased-array, and free-draw presets, signed/intensity views, and PNG export.

## References

- [Falstad 2D Ripple Tank Applet](https://www.falstad.com/ripple/)
- [PhET Wave Interference Simulation](https://phet.colorado.edu/en/simulations/wave-interference)
- [Taflove & Hagness — Computational Electrodynamics: The FDTD Method](https://en.wikipedia.org/wiki/Finite-difference_time-domain_method)

## V0–V3 Iteration & Independent Review Log

- **V0**: Initial architecture, claim registration on lab/coordination, and minimal runnable scaffold.
- **V1**: Complete core implementation, interactive UI/CLI, automated unit tests, and exploratory benchmarks.
- **V2**: Reviewer A PASS: verified Courant number sqrt(0.22)=0.4690 < 0.7071 (33.7% below 2D CFL limit); 1,000-step Python stability stress test stayed bounded (max|u|=5.128, finite=True).
- **V3**: Applied all Critical/Major fixes, full regression suite PASS (10/10 Python suites + 7/7 HTML node --check), catalog & compliance verified.
