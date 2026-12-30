# 全局最小割算法扩展与精确恢复基准台 (Stoer-Wagner vs Karger vs Pure Karger-Stein vs MaxFlow)

- **槽位 / 批次**: `P03` / `20261230-g19y`
- **分类**: `G` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在稀疏桥接图、稠密桥接图（N=16..64, 5 种子）与困难桥接恢复测试（N=28, 40 次重复）上，实测对比确定性 Stoer-Wagner、纯随机 Karger、纯随机递归 Karger-Stein（无确定性捷径）与 SciPy 重复最大流（Repeated MaxFlow）的单线程墙钟耗时、幂律扩展指数与 95% Wilson CI 精确恢复概率。

## 核心机制

采用 O(V²) 增量权重收缩与纯随机 Karger-Stein（k≤6 基例两轮随机收缩，严禁偷用 Stoer-Wagner），同时补齐不连通图返回 0 与负权/小数权边界防护。

## V2–V3 实测结果与验收结论

单线程 N=64 实测：稀疏桥接图下 Stoer-Wagner（10.86 ms, α=2.66±0.17）与 SciPy Repeated MaxFlow（10.93 ms, α=1.00±0.06）几乎持平，Karger 10 trials 为 12.13 ms（α=1.27±0.07），而纯随机 Karger-Stein 2 trials 因递归分支常数高达 607.71 ms（α=2.63±0.47）；稠密桥接图趋势一致（Stoer-Wagner 11.00 ms vs MaxFlow 12.14 ms vs Karger 11.92 ms vs Karger-Stein 605.65 ms）。但在 N=28 困难桥接图（40 次重复）上，Karger 的精确恢复率随试验数 T=1/2/5/10/20 从 20.0% 缓升至 35.0%/57.5%/80.0%/97.5%，而纯随机 Karger-Stein 从 T=1 起即保持 100.0%（95% Wilson CI [91.2%, 100%]）。

## V2 独立对抗评审整改摘要

- 移除 V1 Karger-Stein 基例中的 Stoer-Wagner 捷径，改为纯随机收缩（k≤6 基例 + t=min(k-1, ceil(1+k/√2)) 防死循环）。
- 实现 O(V²) 边权向量收缩并补齐不连通图零割返回、负权/小数权边界校验。
- 补齐困难桥接图 95% Wilson 置信区间与底部共享图例，经 view_file 实图复验。

## 参考项目与文献

- https://people.stfx.ca/tjsmith/lec/W23CSCI435/Kar93.pdf
- https://people.csail.mit.edu/karger/Papers/contract.pdf
- https://www.semanticscholar.org/paper/A-new-approach-to-the-minimum-cut-problem-Karger-Stein/9c4f25dc2739b8fff579264374e6ded0679958b5
- https://www.ndl.gov.in/re_document/acm_dl/1234567_acm/5414
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.connectivity.stoerwagner.stoer_wagner.html
