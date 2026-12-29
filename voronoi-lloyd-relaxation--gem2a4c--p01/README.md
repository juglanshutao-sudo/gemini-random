# Lloyd's Algorithm Centroidal Voronoi Relaxation & Energy Decay Lab

- **Project ID**: `voronoi-lloyd-relaxation--gem2a4c--p01`
- **Batch**: `20261230-gem-2a4c` (`P01`, Category `A`)
- **Entrypoint**: `index.html`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Interactive HTML5 Canvas lab visualizing Lloyd's algorithm for Centroidal Voronoi Tessellations (CVT) with uniform, radial, and center-ring density weightings, real-time quantization energy decay sparkline, and max site shift telemetry.

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer A flagged weight-change energy/iteration state inconsistency and grid-vs-canvas px unit label mismatch.
- **V3**: Fixed weightSel handler to stop timer & reset iter consistently with Start energy; converted maxShift telemetry to true canvas px; passed node --check.

## Authoritative References
- [Lloyd (1982) Least Squares Quantization in PCM, IEEE Trans. Information Theory](https://ieeexplore.ieee.org/document/1056489)
- [Du, Faber & Gunzburger (1999) Centroidal Voronoi Tessellations: Applications and Algorithms, SIAM Review](https://epubs.siam.org/doi/10.1137/S0036144599352836)
- [D3-Delaunay / Voronoi Tessellation Reference](https://github.com/d3/d3-delaunay)
