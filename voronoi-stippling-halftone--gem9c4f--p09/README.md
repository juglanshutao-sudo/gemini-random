# P09 — Voronoi Stippling, Bayer Ordered & Floyd-Steinberg Halftone Studio

- **Project ID**: `voronoi-stippling-halftone--gem9c4f--p09`
- **Batch**: `20261230-gem-9c4f` | **Category**: `D` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html` | **Independent Reviews**: `1`

## Overview
Interactive 1-bit halftoning and stippling studio comparing density-weighted Lloyd-relaxed Voronoi stippling, Bayer 4x4/8x8 ordered dithering, serpentine Floyd-Steinberg error diffusion, and naive thresholding with linear-light 8x8 local-tone RMSE.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: Independent Reviewer C flagged missing stippling mode despite directory name, non-serpentine unclamped Floyd-Steinberg diffusion, and sRGB-space rather than linear-light RMSE.
- **V3 (Fixes & Regression)**: Added deterministic density-weighted Lloyd Voronoi stippling mode, upgraded Floyd-Steinberg to serpentine scan with [0,1] clamping, and switched 8x8 RMSE to linear light (sRGB^2.2); verified with node --check.

## Authoritative References
- [Secord (2002) Weighted Voronoi Stippling, NPAR](https://dl.acm.org/doi/10.1145/508530.508537)
- [Bayer (1973) An Optimum Method for Two-Level Rendition of Continuous-Tone Pictures, IEEE ICC](https://en.wikipedia.org/wiki/Ordered_dithering)
- [Floyd & Steinberg (1976) An Adaptive Algorithm for Spatial Greyscale, Proc. SID](https://en.wikipedia.org/wiki/Floyd%E2%80%93Steinberg_dithering)
