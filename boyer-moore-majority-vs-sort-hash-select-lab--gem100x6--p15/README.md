# Boyer-Moore 多数投票 (1-Pass / 2-Pass) vs HashCount / SortMedian / RandSample 12 种子探索实验

- **项目编号**：`boyer-moore-majority-vs-sort-hash-select-lab--gem100x6--p15`
- **所属批次**：`20270102-gem-100x6`（槽位 `P15`，类别 `D · 探索研发与对照实验`）
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名（已完成 V0—V3 迭代闭环）
- **官方实验结论**：`部分成立`

## 项目简介

12 种子（N=50,000）流式多数元素检测对照实验：BoyerMoore_2Pass 实现 100.0% 准确率且仅需 2.0 辅助槽位（对比 HashCount 500.0 槽、SortMedian 50,000.0 槽）；省略第二遍验证的 BoyerMoore_1Pass 在无绝对多数（45%）分布下准确率暴跌至 0.0%；RandSample_k64 在 51% 窄多数下错误率达 50.0%（>30%），在 45% 无多数下错误率 8.33%（≤30%）。官方结论：部分成立。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 3 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：综合 3 名独立评审（Reviewer-A/C 判定 PASS，Reviewer-B 判定 PASS_WITH_FIXES）将零方差确定性差异时的 paired_t 统计量由 0.0 改为 None 以杜绝误导，重跑实验完全通过。

## 权威参照

- [Boyer, R. S. & Moore, J. S. (1991): MJRTY — A Fast Majority Vote Algorithm](https://doi.org/10.1007/978-94-011-3488-0_5)
- [Misra, J. & Gries, D. (1982): Finding Repeated Elements (Science of Computer Programming)](https://doi.org/10.1016/0167-6423(82)90012-0)
- [Cormen, T. H. et al. (2022): Introduction to Algorithms (4th ed.) — Randomized Algorithms & Streaming](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
