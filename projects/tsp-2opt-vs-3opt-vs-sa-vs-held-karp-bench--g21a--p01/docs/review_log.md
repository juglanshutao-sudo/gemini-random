# Review & Remediation Log — P01 (tsp-2opt-vs-3opt-vs-sa-vs-held-karp-bench--g21a--p01)

- **Batch**: `20261230-g21a`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复 Or-opt 环形边界缺失并诚实重命名为 2-opt+Or-opt（非完整 3-opt）。
- 将模拟退火步数按 4N² 缩放并按平均边长自适应初温 t0，周期重算 cur_len 消除浮点漂移。
- 解决 Panel A 配色冲突、添加最大值须线与 Held-Karp N=14 参考星标，经 view_file 实图复验清晰。

## Post-Remediation Verification

N=14（16 种子）上 Held-Karp 精确解中位耗时 116.79 ms；均匀分布均值最优间隙为 MST-2x 23.74%、2-opt 1.26%、SA (scaled) 0.88%、2-opt+Or-opt 0.29%；聚类分布下 2-opt+Or-opt 达 0.00%、2-opt 0.07%、SA 0.18%、MST-2x 16.52%。N=60（10 种子）上 2-opt+Or-opt 路径最短（6.330, 14.97 ms），优于 SA (scaled)（6.474, 36.63 ms）、2-opt（6.532, 5.64 ms）与 MST-2x（8.006, 0.36 ms）。
