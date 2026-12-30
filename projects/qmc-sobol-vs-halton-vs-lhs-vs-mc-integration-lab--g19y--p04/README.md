# 高维准蒙特卡洛积分收敛阶实验室 (Owen Sobol vs Scrambled Halton vs LHS vs PRNG MC)

- **槽位 / 批次**: `P04` / `20261230-g19y`
- **分类**: `E` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在 32 次独立重复（SeedSequence 严格隔离流）与样本量 N∈[64, 2048] 下，跨光滑乘积（d=5）、Genz 拐角指数（d=10）与间断示性函数（d=5）三类解析已知真值的高维积分，定量对比 Owen 扰动 Sobol、扰动 Halton、拉丁超立方（LHS）与标准伪随机蒙特卡洛（PRNG MC）的 RMSE、经验收敛阶 α 与 Holm-Bonferroni 校正 Mann-Whitney U 检验。

## 核心机制

以 SeedSequence 为每组 (task, method, N, rep) 生成独立无相关随机流，直接与解析积分真值求 32 次重复 RMSE 并拟合 log-log 收敛斜率 α 及 95% CI，揭示 QMC 在光滑函数上的近 O(N⁻¹) 优势与在间断函数上的 O(N⁻⁰·⁵⁷) 退化边界。

## V2–V3 实测结果与验收结论

32 次重复（N=2048）实测：光滑乘积（d=5）下 Owen Sobol（RMSE=0.00220, α=0.962±0.115）与 Scrambled Halton（0.00351, α=0.939±0.143）逼近 O(N⁻¹)，较 PRNG MC（0.02781, α=0.535±0.054）降低误差 12.6×；Genz 拐角指数（d=10）下 Sobol（0.01235, α=0.687）与 Halton（0.01443, α=0.841）较 MC（0.05665, α=0.509）仍降误差 4.6×；而在间断示性函数（d=5）下，Sobol（0.00325, α=0.572）与 Halton（0.00543, α=0.575）收敛阶明显回落至接近 MC（0.01113, α=0.538），实证 Hardy-Krause 有界变差假设失效的理论边界。

## V2 独立对抗评审整改摘要

- 将重复次数由 12 提升至 32 并全面改用 numpy.random.SeedSequence 生成独立流。
- 加入 Holm-Bonferroni 校正 Mann-Whitney U 显著性检验与底部共享图例。
- 三联图完成 view_file 实图复验，曲线、参考斜率线与统计框清晰无遮挡。

## 参考项目与文献

- https://www.mathnet.ru/eng/zvmmf7334
- https://eudml.org/doc/131448
- https://artowen.su.domains/reports/siggraph03.pdf
- https://www.math.ucla.edu/~caflisch/Pubs/Pubs1995-1999/actaNumerica1998.pdf
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.Sobol.html
