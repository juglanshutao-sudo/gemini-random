# P14 · Young's Double-Slit Interference & Far-Field Fraunhofer Diffraction Simulator

- **Project ID**: `double-slit-fresnel-diffraction--gem12e7--p14`
- **Batch**: `20261230-gem-12e7` | **Category**: `F (物理与科学仿真)` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html` | **Independent Reviews**: `1`

## Overview
Interactive physical optics simulator computing exact far-field Fraunhofer double-slit intensity I(θ) = I₀·cos²(πd·sinθ/λ)·sinc²(πa·sinθ/λ) with wavelength-to-RGB fringe rendering, missing-order detection, and a companion Python numerical verifier.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 176 prior projects; registered on `lab/coordination`.
- **V1**: Implemented `index.html` and passed automated self-tests / baseline verification.
- **V2**: Completed 1 independent read-only subagent review(s).
- **V3**: Clarified UI and regime badge as Far-Field Fraunhofer (F = a²/λL ≪ 1); synced slit-width slider DOM value when clamped to d; guarded degenerate d/a=1 single-slit limit; replaced raw LaTeX with clean Unicode.

## Authoritative References
- [Hecht (2017) Optics, 5th Edition — Pearson (Chapter 10: Diffraction)](https://www.pearson.com/en-us/subject-catalog/p/optics/P200000006793)
- [Born & Wolf (2019) Principles of Optics, 7th Edition — Cambridge University Press](https://doi.org/10.1017/9781108769914)
- [Dan Bruton — Approximate RGB Values for Visible Wavelengths](https://www.physics.sfasu.edu/astro/color/spectra.html)
