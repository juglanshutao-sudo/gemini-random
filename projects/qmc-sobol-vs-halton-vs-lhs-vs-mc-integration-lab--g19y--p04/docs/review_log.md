# Review & Remediation Log — P04 (qmc-sobol-vs-halton-vs-lhs-vs-mc-integration-lab--g19y--p04)

- **Batch**: `20261230-g19y`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 将重复次数由 12 提升至 32 并全面改用 numpy.random.SeedSequence 生成独立流。
- 加入 Holm-Bonferroni 校正 Mann-Whitney U 显著性检验与底部共享图例。
- 三联图完成 view_file 实图复验，曲线、参考斜率线与统计框清晰无遮挡。

## Post-Remediation Verification

32 次重复（N=2048）实测：光滑乘积（d=5）下 Owen Sobol（RMSE=0.00220, α=0.962±0.115）与 Scrambled Halton（0.00351, α=0.939±0.143）逼近 O(N⁻¹)，较 PRNG MC（0.02781, α=0.535±0.054）降低误差 12.6×；Genz 拐角指数（d=10）下 Sobol（0.01235, α=0.687）与 Halton（0.01443, α=0.841）较 MC（0.05665, α=0.509）仍降误差 4.6×；而在间断示性函数（d=5）下，Sobol（0.00325, α=0.572）与 Halton（0.00543, α=0.575）收敛阶明显回落至接近 MC（0.01113, α=0.538），实证 Hardy-Krause 有界变差假设失效的理论边界。
