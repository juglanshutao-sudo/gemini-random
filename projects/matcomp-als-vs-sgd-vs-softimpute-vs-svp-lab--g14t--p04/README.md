# 低秩矩阵补全算法对比实验室 (ALS vs Biased SGD vs Soft-Impute CV vs SVP)

- **批次 / 槽位**: `20261230-g14t` / `P04`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

从零实现交替最小二乘 ALS、带偏置随机梯度下降 Biased SGD、基于内层验证集暖启动调参的核范数凸松弛 Soft-Impute (CV) 与单调回溯奇异值投影 SVP，在 50%–88% 缺失率相变与 σ=0.02–0.35 噪声水平下量化留出测试集 RMSE 与单线程耗时。

## 核心机制

将 Soft-Impute 升级为沿递减阈值路径的 15% 内层验证集暖启动交叉验证（Mazumder et al. 2010 暖启动重拟合），为 SVP 加入单调残差回溯线搜索，将 ALS 未观测行/列置零而非保留随机初值，并解耦数据种子与算法初始化种子（offset=1000）。

## V2–V3 实测结果与验收结论

单线程 BLAS（60×50, 真秩 4, 6 seeds, 解耦初始化种子）实测：缺失率 50%–80% 区间 SVP 精度与速度双优（50% RMSE=0.0344/13.84ms, 70% 0.0542/47.92ms, 80% 0.1808/44.23ms），ALS 在 50%–70% 紧随其后（0.0356/0.0696）但在 80% 发生非凸相变跃升至 0.9477；极端 88% 缺失下，凸松弛 Soft-Impute (CV) 以 RMSE=0.8568 反超全部非凸方法（SVP 0.9583, Biased SGD 1.1546, ALS 1.2182）；在 75% 缺失高噪声 σ=0.35 下，Soft-Impute (CV)（0.5965, IQR 0.5839–0.6183）与 SVP（0.5972）稳定性远超 ALS（1.1094）。

## V2 独立对抗评审整改摘要

- 修复 ALS 未观测行/列残留随机初始化值缺陷（置零）及 rmse_on_mask 空掩码除零风险；为 SVP 实现单调残差回溯线搜索并暴露 max_eta。
- 彻底消除超参偏见：为 Soft-Impute 实现 7 点递减路径内层验证集暖启动 CV（含暖启动重拟合），优化 Biased SGD 学习率/正则，并解耦数据种子与初始化种子。
- 导出全缺失率 ms_p25/ms_p75，Panel C 改为全缺失率耗时曲线+IQR 带，Panel A 扩宽 xlim(47,91) 并补充主标题，经 view_file 视觉复验无缺陷。

## 参考项目与文献

- https://arxiv.org/abs/0805.4471
- https://people.eecs.berkeley.edu/~brecht/papers/08.Candes.Recht.MatrixCompletion.pdf
- https://www.jmlr.org/papers/v11/mazumder10a.html
- https://proceedings.neurips.cc/paper_files/paper/3904-guaranteed-rank-minimization-via-singular-value-projection.pdf
- https://www.semanticscholar.org/paper/Matrix-Factorization-Techniques-for-Recommender-Koren-Bell/d4bbcc842f22547eaf5884251eaa68251895dccb
- https://www.researchgate.net/publication/220788980_Large-Scale_Parallel_Collaborative_Filtering_for_the_Netflix_Prize
