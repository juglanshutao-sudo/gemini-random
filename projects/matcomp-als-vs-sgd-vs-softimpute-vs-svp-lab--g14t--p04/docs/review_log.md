# Review & Remediation Log — P04 (matcomp-als-vs-sgd-vs-softimpute-vs-svp-lab--g14t--p04)

- **Batch**: `20261230-g14t`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复 ALS 未观测行/列残留随机初始化值缺陷（置零）及 rmse_on_mask 空掩码除零风险；为 SVP 实现单调残差回溯线搜索并暴露 max_eta。
- 彻底消除超参偏见：为 Soft-Impute 实现 7 点递减路径内层验证集暖启动 CV（含暖启动重拟合），优化 Biased SGD 学习率/正则，并解耦数据种子与初始化种子。
- 导出全缺失率 ms_p25/ms_p75，Panel C 改为全缺失率耗时曲线+IQR 带，Panel A 扩宽 xlim(47,91) 并补充主标题，经 view_file 视觉复验无缺陷。

## Post-Remediation Verification

单线程 BLAS（60×50, 真秩 4, 6 seeds, 解耦初始化种子）实测：缺失率 50%–80% 区间 SVP 精度与速度双优（50% RMSE=0.0344/13.84ms, 70% 0.0542/47.92ms, 80% 0.1808/44.23ms），ALS 在 50%–70% 紧随其后（0.0356/0.0696）但在 80% 发生非凸相变跃升至 0.9477；极端 88% 缺失下，凸松弛 Soft-Impute (CV) 以 RMSE=0.8568 反超全部非凸方法（SVP 0.9583, Biased SGD 1.1546, ALS 1.2182）；在 75% 缺失高噪声 σ=0.35 下，Soft-Impute (CV)（0.5965, IQR 0.5839–0.6183）与 SVP（0.5972）稳定性远超 ALS（1.1094）。
