# 二分图最大匹配与指派算法扩展基准台 (Hopcroft-Karp vs Kuhn vs Hungarian vs SciPy LSA)

- **批次 / 槽位**: `20261230-g16v` / `P03`
- **类别 / 标签**: `G` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

对比纯增广路搜索模式下的 Hopcroft-Karp（O(E√V)）与预分配数组版迭代 Kuhn（O(VE)）在稀疏随机图与真对抗增广链上的双对数时间复杂度扩展，并在稠密带权指派问题上实现纯 Python 匈牙利算法与 SciPy C++ Jonker-Volgenant（linear_sum_assignment）的精确等价与吞吐对照。

## 核心机制

关闭会掩盖复杂度差异的贪心初始化捷径并构造反序冲突对抗链迫使 Kuhn 退化至严格 O(n²)；将匈牙利算法硬编码 INF=1e18 升级为 math.inf 消除大权重假死漏洞，并强制校验方阵与 SciPy LSA 成本精确一致。

## V2–V3 实测结果与验收结论

单线程 8 种子实测：Sparse Random (deg=4, n=1200) 下 Hopcroft-Karp 仅需 3.62 ms（α=1.15±0.04 SE, R²=0.996），比 Kuhn（35.40 ms, α=1.85±0.02 SE, R²=1.000）快 9.8×；真对抗链 Adversarial Chain (n=1200) 下 Kuhn 退化至精确二次复杂度 α=2.00±0.01 SE (R²=1.000, 187.78 ms)，而 Hopcroft-Karp 保持近线性 α=0.97±0.01 SE (R²=1.000, 0.64 ms)，实现 293× 加速；带权指派（n=240）Python 匈牙利算法（65.89 ms, α=2.32±0.03 SE）与 SciPy C++ LSA（1.93 ms, α=2.05±0.05 SE）全部样本成本误差 <1e-9。

## V2 独立对抗评审整改摘要

- 修复 P0 基准失效：关闭默认贪心初始化捷径并重构反序冲突对抗链，使 Kuhn 真实暴露 α=2.00 二次退化而 Hopcroft-Karp 达到 293× 优势。
- 修复 P0 数值假死漏洞：将 hungarian_min_cost 的硬编码 INF=1e18 替换为 math.inf，增加非方阵与非有限值校验，并引入 SciPy linear_sum_assignment 精确对拍。
- 将 Kuhn 的 parent_v 改为预分配数组、移除 Hopcroft-Karp 死代码 edge_v，图表显式标明 ±SE 与 R² 及离散矩阵维度刻度，经 view_file 实图复验。

## 参考项目与文献

- https://epubs.siam.org/doi/10.1137/0202019
- https://web.eecs.umich.edu/~pettie/matching/Kuhn-hungarian-assignment.pdf
- https://cp-algorithms.com/graph/hungarian-algorithm.html
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.bipartite.matching.hopcroft_karp_matching.html
- https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html
