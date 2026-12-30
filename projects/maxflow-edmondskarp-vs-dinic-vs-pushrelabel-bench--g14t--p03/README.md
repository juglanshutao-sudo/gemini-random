# 最大流 / 最小割算法跨拓扑扩展基准台 (Edmonds-Karp vs Dinic vs Push-Relabel)

- **批次 / 槽位**: `20261230-g14t` / `P03`
- **类别 / 标签**: `G` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

从零实现 Edmonds-Karp、迭代栈阻塞流 Dinic 与带 Gap 启发式的 FIFO Push-Relabel 三类精确最大流/最小割算法，在分层网格图、稠密随机容量图（p=0.45）与单位容量二分图匹配三类拓扑上开展双对数经验复杂度标定与最大流=最小割强对偶验证。

## 核心机制

将 Dinic DFS 改造为迭代栈实现以免疫长路径递归溢出，解除 10^18 人工容量上限并拦截负容量边；在基准中严格分离构图与纯求解耗时（solve-only），以 6 种子 × 3 重复乱序执行并输出 OLS 斜率 α ± SE 与 R²。

## V2–V3 实测结果与验收结论

单线程 6 种子 × 3 重复（纯求解耗时, 全部通过 max-flow == min-cut 校验）实测：分层网格图（V=218, E=602）上迭代 Dinic 最快（0.984ms, α=1.33±0.03, R²=1.00），领先 Push-Relabel（3.163ms, α=1.54±0.06）3.2x、领先 Edmonds-Karp（9.461ms, α=1.95±0.02）9.6x；稠密随机图（p=0.45, V=100, E=4460）上 Push-Relabel 扩展指数最优（α=1.82±0.07, 3.334ms）并在 V=100 反超 Dinic（3.436ms, α=2.17±0.15），领先 EK（10.727ms, α=2.64±0.06）3.2x；单位容量二分图（V=442, E=1760）上 Push-Relabel（2.220ms, α=1.16±0.01）与 Dinic（2.285ms, α=1.39±0.03）较 EK（17.369ms, α=1.92±0.02）提速 7.8x。

## V2 独立对抗评审整改摘要

- 将 Dinic 阻塞流 DFS 重构为迭代栈实现（通过 n=1500 长链单测零 RecursionError），移除 10^18 容量上限（通过 10^25 大容量单测），并增加负容量边 ValueError 校验与 Push-Relabel gap() 指针重置。
- 基准计时严格剥离构图开销改为 solve-only 口径，加入预热与 3x 重复取中位数，并利用 scipy.stats.linregress 输出 α ± SE 与 R²。
- 图表加密对数纵轴刻度并使用空心三角区分 Push-Relabel 与 Dinic 重叠曲线，经 view_file 视觉复验清晰可读。

## 参考项目与文献

- https://web.eecs.umich.edu/~pettie/matching/Edmonds-Karp-network-flow.pdf
- https://www.cs.princeton.edu/courses/archive/fall03/cs528/handouts/a%20new%20approach.pdf
- https://cp-algorithms.com/graph/dinic.html
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.flow.maximum_flow.html
- https://en.wikipedia.org/wiki/Dinic%27s_algorithm
