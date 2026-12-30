# 后缀数组（O(n log n) 基数倍增）与 Kasai O(n) LCP 核心字符串引擎

- **项目 ID**：`suffix-array-lcp-kasai-engine--gem38g5--p16`
- **所属批次**：`20261231-gem-38g5`（槽位 `P16`，类别 `E` — 经典图论与算法核心引擎）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`suffix_lcp_engine.py`
- **独立评审**：1 名独立只读评审员

## 项目简介
纯 Python 实现 O(n log n) 计数排序倍增后缀数组与 Kasai O(n) 最长公共前缀（LCP）数组，支持本质不同子串计数、最长重复子串及二分全匹配检索，通过 50 组随机串朴素预言机、Unicode/空字符边界及 n=20,000 周期串压测。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审 PASS：50/50 预言机、Unicode、空串、空字符与 n=20,000 压测全部零误差通过。

## 权威参照
- [Manber, U. & Myers, G. (1993) — Suffix Arrays: A New Method for On-Line String Searches, SIAM J. Comput.](https://epubs.siam.org/doi/10.1137/0222058)
- [Kasai, T. et al. (2001) — Linear-Time Longest-Common-Prefix Computation in Suffix Arrays, CPM](https://link.springer.com/chapter/10.1007/3-540-48194-X_17)
- [CP-Algorithms — Suffix Array & Kasai's Algorithm](https://cp-algorithms.com/string/suffix-array.html)
