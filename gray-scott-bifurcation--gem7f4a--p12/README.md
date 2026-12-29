# Gray-Scott Bifurcation Atlas (`P12`)

- **项目编号**：`gray-scott-bifurcation--gem7f4a--p12`
- **类别**：F · 工程与科研
- **当前状态**：`已完成`（阶段 `V3`，独立评审数 `3`）

## 项目简介

Exploratory numerical PDE study of 2D Gray-Scott reaction-diffusion phase boundaries comparing Uniform vs Balanced Adaptive sampling across 3 seeds and Forward Euler vs Heun RK2 vs RK4 CFL stability.

## 探索假设与研究结论

- **可反驳假设**：Adaptive spatial-frequency boundary sampling in (F,k) parameter space achieves higher phase-boundary localization F1 and phase accuracy per compute budget than uniform grid sweeps, while higher-order integrators extend CFL stability.
- **研究结论标签**：`仅部分获得支持`

## 优秀参照与差距对比

- **Pearson (1993) Science** (https://www.science.org/doi/10.1126/science.261.5118.189): 256x256 long-time runs vs our 32x32-64x64 rapid parameter sweep
- **Karl Sims Reaction-Diffusion Tutorial** (https://www.karlsims.com/rd.html): Documented 0.3x continuous Laplacian scaling explicitly per V2 review
- **Ready Reaction-Diffusion Simulator** (https://github.com/GollyGang/ready): GPU speed vs our reproducible Python/NumPy quantitative experiment harness

## V0—V3 实质迭代记录

- **V0**: Implement vectorized 9-point Gray-Scott PDE solver and spectral entropy classifier — Built gray_scott_lab.py and initial 16x16 sweep *(验证：256-point sweep ran in 23.37s; uniform F1=0.7583 vs naive adaptive F1=0.6872)*
- **V1**: Render canonical pattern plates and phase atlas visualization — Generated evidence/phase_atlas_plates.png and experiment_results.json *(验证：Visual inspection via view_file confirmed clear Turing patterns & extinction cliff)*
- **V2**: Resolve all flaws caught by Independent Reviewers #1, #2, and #3 — Extended CFL sweep to dt=1.0..10.5 with RK4 + L2 accuracy vs dt=0.25 ref; replaced inverted pure-entropy threshold with spatio-temporal classifier (rfft2 + temporal_delta); added boundary-inclusive [0,5,10,15] balanced adaptive sampler across 3 seeds *(验证：Euler/RK2 diverged at dt=8.0 while RK4 stayed stable through dt=9.5 (L2=0.0641); canonical Mitosis/Coral/Worms all classified accurately)*
- **V3**: Multi-seed ablation and honest scientific verdict — Ran 3-seed comparison (seeds 1, 7, 42) and generated evidence/phase_atlas_v3.png + experiment_results_v3.json *(验证：Balanced Adaptive beat Uniform on Phase Accuracy (0.8672 vs 0.8555) across all 3 seeds, while Uniform retained slight Boundary F1 edge (0.7402 vs 0.7193) -> honest label: 仅部分获得支持)*

## 独立评审闭环摘要

3 independent reviewers (Problem/Literature, Method/Code, Reproduction/Counterexamples) audited P12. Major classifier inversion, CFL range gap, and exploration-collapse flaws were all fixed and re-verified.
