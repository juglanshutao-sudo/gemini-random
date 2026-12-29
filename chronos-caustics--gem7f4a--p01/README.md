# Chronos Caustics (`P01`)

- **项目编号**：`chronos-caustics--gem7f4a--p01`
- **类别**：A · 视觉与交互作品
- **当前状态**：`已完成`（阶段 `V3`，独立评审数 `1`）

## 项目简介

Real-time 2D spectral Snell/Fresnel photon caustics & refractive glass sculpture studio with Narkowicz ACES filmic tonemapping, 4 optical presets, interactive manipulation, and PNG/JSON export.

## 优秀参照与差距对比

- **Ray Optics Simulation (ricktu288)** (https://phydemo.app/ray-optics/): 2D Snell/Fresnel interactivity and lens presets; added progressive ACES caustic accumulation
- **WebGL Water Caustics (Evan Wallace)** (https://madebyevan.com/webgl-water/): GPU shader speed vs our CPU Canvas2D progressive photon tracer
- **Shadertoy Optical Studies** (https://www.shadertoy.com/): Upgraded from exponential tonemap to Narkowicz ACES + sRGB transfer in V3

## V0—V3 实质迭代记录

- **V0**: Verify 2D Snell refraction, Fresnel reflection, and progressive RGB photon accumulation — Built initial HTML5 Canvas ray-tracer with 6-band spectral dispersion *(验证：Verified JS syntax via node --check and physics path formulas)*
- **V1**: Complete interactive studio with 4 presets, element creation, and PNG/JSON export — Added Cardioid/Prism/Doublet/Cathedral presets, drag/wheel UX, PNG & JSON export *(验证：JS syntax check passed; headless Chromium screenshot blocked by container dbus/zygote (recorded honestly))*
- **V2**: Fix all physics and UX bugs found by Independent Reviewer #1 — Fixed glass->air Schlick cosT, clamped nGlass>=1.0001, reduced ray offset 0.5->0.02px, added emitter angle slider & Delete shortcut, reused ImageData buffer *(验证：Re-verified via node --check and code inspection)*
- **V3**: Improve caustic color fidelity and dynamic range — Replaced exponential curve with Narkowicz ACES filmic tonemap + 1/2.2 sRGB transfer *(验证：Verified zero syntax errors and tonemap monotonicity)*

## 独立评审闭环摘要

Independent Reviewer #1 audited optical physics, UX, and reference gaps; 8 findings identified in V2 and fixed/re-verified in V2-V3.
