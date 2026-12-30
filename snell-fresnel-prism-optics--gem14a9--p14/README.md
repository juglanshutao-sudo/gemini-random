# Snell-Fresnel Chromatic Prism Dispersion & Polarization Optics Lab

- **Project ID**: `snell-fresnel-prism-optics--gem14a9--p14`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P14` | **Category**: `F (光学仿真与数值验证)`
- **Entrypoint**: `index.html` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`
## Overview

Interactive HTML5 optical prism dispersion workbench using exact Schott N-BK7 / N-SF11 Sellmeier equations across 400–700 nm, bounded segment ray-prism intersection, Total Internal Reflection (TIR) internal bounce tracing, Fresnel Rs/Rp reflectance readout, and an independent Python numerical verifier.

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `index.html` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Replaced unbounded line intersection with bounded intersectRaySeg (u in [0,1]), traced internal TIR rays cleanly to prism base/left face instead of clipping, and computed angular dispersion spread dynamically across all transmitted wavelengths.

## Authoritative References

- [Hecht, E. (2017) Optics, 5th Edition — Ch. 4 & 5 Reflection, Refraction & Prisms](https://en.wikipedia.org/wiki/Fresnel_equations)
- [SCHOTT Optical Glass Data Sheets — Sellmeier Dispersion Formula (N-BK7 / N-SF11)](https://refractiveindex.info/?shelf=glass&book=BK7&page=SCHOTT)
- [Born, M. & Wolf, E. (1999) Principles of Optics, 7th Ed. — Ch. 1.5 Fresnel Formulae](https://doi.org/10.1017/CBO9781139644181)
