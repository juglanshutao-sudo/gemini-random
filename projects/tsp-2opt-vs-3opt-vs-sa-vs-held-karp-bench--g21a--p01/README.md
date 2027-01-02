# 欧氏 TSP 求解器精度与规模扩展基准台 (Held-Karp vs MST-2x vs 2-opt vs 2-opt+Or-opt vs SA)

- **批次 / 槽位**: `20261230-g21a` / `P01`
- **分类**: `F` ｜ **探索研发**: `True` ｜ **真实需求**: `False`
- **入口**: `src/run_benchmark.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `passed_real_png_visual_inspection`

## 简介

在均匀与四簇欧氏平面实例（N=14 精确对比 16 种子；N=15..60 扩展 10 种子）下，定量对比精确 Held-Karp 位掩码 DP、MST 2-近似、2-opt、循环 2-opt+Or-opt 与规模自适应模拟退火（4N² 步）的最优间隙、路径长度与单线程耗时。

## 核心机制

修复 Or-opt 环形边界缺失与 SA 固定步数/初温失配，引入自适应初始温度（按均值边长缩放）与定期精确重算防浮点漂移，并用中性色/斜纹分离 Panel A 分布图例与算法曲线颜色。

## V2 基准与测试结果

N=14（16 种子）上 Held-Karp 精确解中位耗时 116.79 ms；均匀分布均值最优间隙为 MST-2x 23.74%、2-opt 1.26%、SA (scaled) 0.88%、2-opt+Or-opt 0.29%；聚类分布下 2-opt+Or-opt 达 0.00%、2-opt 0.07%、SA 0.18%、MST-2x 16.52%。N=60（10 种子）上 2-opt+Or-opt 路径最短（6.330, 14.97 ms），优于 SA (scaled)（6.474, 36.63 ms）、2-opt（6.532, 5.64 ms）与 MST-2x（8.006, 0.36 ms）。

## V2 独立对抗评审整改摘要

- 修复 Or-opt 环形边界缺失并诚实重命名为 2-opt+Or-opt（非完整 3-opt）。
- 将模拟退火步数按 4N² 缩放并按平均边长自适应初温 t0，周期重算 cur_len 消除浮点漂移。
- 解决 Panel A 配色冲突、添加最大值须线与 Held-Karp N=14 参考星标，经 view_file 实图复验清晰。

## 参考项目与文献

- https://epubs.siam.org/doi/10.1137/0110015
- https://www.cs.princeton.edu/~bwk/btl.mirror/tsp.pdf
- http://wexler.free.fr/library/files/kirkpatrick%20(1983)%20optimization%20by%20simulated%20annealing.pdf
- https://d-nb.info/1259950611/34
- https://www.math.uwaterloo.ca/tsp/concorde/
- https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/
