# NodeGraph Shader Bench (`P09`)

- **Project ID**: `shader-node-bench--gem7f4a--p09`
- **Batch**: `20261230-gem-7f4a` | **Category**: `D` (创作与设计工具) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `index.html`

## Overview
Seamless tileable procedural PBR texture workbench combining periodic FBM noise, periodic Voronoi cells, Sobel tangent-space normal generation, 2x2 lit tiling preview, and complete PNG/GLSL/JSON export.

## References (>= 3)
- **The Book of Shaders (Patricio Gonzalez Vivo)** (https://thebookofshaders.com/): Enforced exact periodic modulo wrapping for seamless 2x2 texture tiling
- **Material Maker (RodZill4)** (https://www.materialmaker.org/): Zero-install single-file browser workbench with instant Albedo/Height/Normal/Lit views
- **Inigo Quilez Voronoi & Value Noise Articles** (https://iquilezles.org/articles/): Integrated Sobel normal map synthesis and matching GLSL fragment shader export

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Fixed Critical stub GLSL exporter: emitGLSL() now outputs complete periodic tileValueNoise, tileFBM, tileVoronoi, finite-difference tangent normal, and diffuse lighting shader code.
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
