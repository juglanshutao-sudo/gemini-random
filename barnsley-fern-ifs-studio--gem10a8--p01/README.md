# Barnsley Fern & IFS Fractal Attractor Studio (`P01`)

- **Project ID**: `barnsley-fern-ifs-studio--gem10a8--p01`
- **Batch**: `20261230-gem-10a8` | **Category**: `A` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html`
- **Independent Reviews**: `1`
## Overview
Interactive 2D Iterated Function System (IFS) studio featuring 4 affine presets, exact 2x2 spectral-norm contractivity check, and 3-scale (16x16/32x32/64x64) box-counting dimension estimator.

## V2 Independent Review -> V3 Fixes
Fixed off-by-one bitshift grid indexing on 520px canvas to exact 16x16/32x32/64x64 3-scale OLS slope; replaced |det(A)| contractivity check with true spectral norm ||A||_2.

## Authoritative References
- [Barnsley (1988) Fractals Everywhere, Academic Press](https://www.sciencedirect.com/book/9780120790623/fractals-everywhere)
- [Hutchinson (1981) Fractals and Self-Similarity, Indiana Univ. Math. J.](https://www.iumj.indiana.edu/IUMJ/FULLTEXT/1981/30/30055)
- [Falconer (2014) Fractal Geometry: Mathematical Foundations and Applications](https://onlinelibrary.wiley.com/doi/book/10.1002/9781118785560)
