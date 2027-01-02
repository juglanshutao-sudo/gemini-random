# 图着色启发式与精确分支定界基准台 (DSATUR vs Smallest-Last vs Welsh-Powell vs Exact BnB)

- **槽位 / 批次**: `P03` / `20261230-g20z`
- **分类**: `G` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在 ER 随机图（N=26, p=0.45, 20 种子精确真值对比）、平面 Delaunay 三角剖分图（N=48, 20 种子）、对抗二分皇冠图（Crown N=24, χ=2）及 N=20..120 扩展曲线上，系统对比 Brélaz DSATUR、Matula-Beck Smallest-Last、Welsh-Powell 与带最大团下界预着色的精确分支定界（Exact BnB）求解器。

## 核心机制

为 Exact BnB 增加贪心最大团下界与颜色对称破缺预着色（中位仅探索 6 节点、0.217 ms 即求解 N=26 精确色数），并对简单无向图施加自环/越界/不对称边强校验。

## V2–V3 实测结果与验收结论

20 种子实测：ER(26, 0.45) 上 Exact BnB 20/20 全解（中位 0.217 ms, 6 节点），DSATUR 精确色数恢复率达 80%（Wilson 95% CI [58.4%, 91.9%]，均值超额 +0.20 色），远胜 Smallest-Last（15%, +1.00 色）与 Welsh-Powell（10%, +1.05 色）；平面 Delaunay(N=48) 上 Smallest-Last（均值 4.60 色，4 色 8/20、5 色 12/20、max 5）与 DSATUR（均值 4.65 色，4 色 7/20、5 色 13/20、max 5）均显著优于 Welsh-Powell（均值 5.00 色，仅 1/20 达 4 色且出现 6 色）；对抗皇冠图（N=24, χ=2）中交替贪心序退化至 12 色，三种启发式均完美恢复 2 色。

## V2 独立对抗评审整改摘要

- 新增 _validate_simple_graph 拒绝自环与不对称边，修复 Smallest-Last 哨兵与 is_valid_coloring 长度校验。
- 在 Exact BnB 中引入贪心最大团下界预着色与节点/耗时遥测，并激活 Crown 对抗图基准与 20 种子 Wilson 95% CI。
- Panel B 标出离散 4 色/5 色频次、Panel C 升级为对数坐标 IQR 带，经 view_file 实图复验清晰可读。

## 参考项目与文献

- https://www.semanticscholar.org/paper/New-methods-to-color-the-vertices-of-a-graph-Br%C3%A9laz/fbf8150f45d4358926e40f7005a2f493f39803ae
- https://academic.oup.com/comjnl/article-abstract/10/1/85/376064
- https://dblp.org/rec/journals/jacm/MatulaB83
- https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.coloring.greedy_color.html
