# 频繁项集挖掘：Apriori vs FP-Growth vs Eclat 12 种子对比实验室 (`P11`)

- **批次**：`20261230-gem-23d0` · **类别**：`E` (探索研发与算法实证实验) · **入口**：`experiment.py`
- **独立评审数**：3 · **状态**：已完成 (`V3`)
- **官方结论**：`部分成立`

## 简介

在 12 种子稠密相关篮子（600 事务）与稀疏 Zipf 零售（1500 事务）双场景下对比 Apriori、FP-Growth 与垂直 Eclat。V3 实测稠密下 Apriori/FP-Growth=2.476×（未达 2.5× 阈值，H1 否证），稀疏下 Eclat 快于 FP-Growth 1.993×（H2 成立），24 组运行频繁项集 100% 等价（H3 成立）；官方结论：部分成立。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：3 名独立评审确认 40/40 随机集及 Han&Kamber 教材集 100% 等价且结论诚实，指出 2 项 MINOR：FP-Tree 哨兵 -1 冲突、稀疏 FP-Growth 存在 GC 尖峰且图表误差棒顶/底裁剪。
- **V3 修复与复验**：V3 修复哨兵判断为 p.parent is not None，加入预热与 gc.collect() 将稀疏 FP-Growth 标准差从 8.27ms 降至 0.78ms，并重绘无裁剪无重叠的 benchmark_plot.png（视觉复检通过）。

## 权威参照

- [R. Agrawal & R. Srikant (1994) — Fast Algorithms for Mining Association Rules (VLDB)](https://www.vldb.org/conf/1994/P487.PDF)
- [J. Han, J. Pei & Y. Yin (2000) — Mining Frequent Patterns without Candidate Generation (SIGMOD)](https://dl.acm.org/doi/10.1145/342009.335372)
- [M. J. Zaki (2000) — Scalable Algorithms for Association Mining (IEEE TKDE, Eclat)](https://ieeexplore.ieee.org/document/846291)
