# Clifford & Peter de Jong Strange Attractor Density Explorer

- **Project ID**: `clifford-dejong-strange-attractor--gem13f2--p02`
- **Batch**: `20261230-gem-13f2` (`P02`)
- **Category**: `A` — 算法艺术与可视化
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `1`

## Overview

Browser-local log-density histogram renderer for Clifford and Peter de Jong 2D trigonometric strange attractors with real-time Benettin maximal Lyapunov exponent estimation, 15k auto-framing probe, and curated chaotic presets.

## How to Run

Open `index.html` directly in a modern browser (zero build step, 100% offline).

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `index.html` and passed initial syntax/unit tests.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Normalized Lyapunov exponent by actual stepsDone (fixing early-break underestimation bias), switched tangent perturbation to normalized diagonal vector, and expanded bounding-box probe to 15,000 samples.

## References

- [Pickover, C. A. (1995) Keys to Infinity — Clifford Attractors](https://paulbourke.net/fractals/clifford/)
- [Bourke, P. (2004) Peter de Jong Attractors — Geometry & Fractals](https://paulbourke.net/fractals/peterdejong/)
- [Benettin, G. et al. (1980) Lyapunov Characteristic Exponents for Smooth Dynamical Systems — Meccanica](https://doi.org/10.1007/BF02128236)
