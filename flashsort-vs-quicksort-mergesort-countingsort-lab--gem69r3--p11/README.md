# P11 · Flashsort 对比 Quicksort / Mergesort / BucketSort 多分布性能边界探索实验

- **项目 ID**：`flashsort-vs-quicksort-mergesort-countingsort-lab--gem69r3--p11`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：D · 探索性算法基准、可证伪假设与统计实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **官方实验结论**：`部分成立`

## 简介

探索研发项目（12 种子，n=3,500，df=11 配对 t 检验）：检验 Neubert Flashsort 是否在均匀分布下显著快于纯 Python Quicksort 与 Mergesort，并在重尾 Pareto(1.6) 分布下显著退化。V3 修复 BucketSort 内置 C 排序混淆因素并随机化执行顺序后，实测均匀分布 Flashsort (2.01±0.16ms) 快于 Mergesort (2.69ms) 但慢于 Quicksort (1.63ms, t=+8.71) 与纯 Python BucketSort (1.14ms)，而重尾退化成立 (16.09ms vs 1.64ms, t=+4.98)，官方结论：部分成立。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）交叉审计：一致指出 V1 中 BucketSort 调用了 C 语言实现的 list.sort() 构成严重语言层级混淆因素，且分类索引 int(c1*(x-mn)) 缺少浮点上界钳位，各算法执行顺序未按种子随机化。
- **V3**：将 BucketSort 桶内排序替换为纯 Python 插入排序以实现 100% 同构纯 Python 公平对照；为 Flashsort/BucketSort 桶索引添加 [0, m-1] 安全钳位；按种子随机打乱四算法执行顺序重跑 12 种子并视觉复验三联图，诚实定论「部分成立」。

## 参考资料

- [Neubert, K.-D. (1998) — The Flashsort1 Algorithm, Dr. Dobb's Journal 23(2), 123–125](https://www.drdobbs.com/database/the-flashsort1-algorithm/184410496)
- [Hoare, C. A. R. (1962) — Quicksort, The Computer Journal 5(1), 10–16](https://doi.org/10.1093/comjnl/5.1.10)
- [Cormen, T. H. et al. (2022) — Introduction to Algorithms (4th ed.), MIT Press](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
