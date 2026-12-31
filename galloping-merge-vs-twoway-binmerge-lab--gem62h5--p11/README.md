# Galloping Merge vs Two-Way/Binary/SqrtJump 有序归并 12 种子探索实验

- **项目编号**：`galloping-merge-vs-twoway-binmerge-lab--gem62h5--p11`（批次 `20261231-gem-62h5` · 槽位 `P11`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **探索研发**：是 ｜ **真实需求证据**：否 ｜ **独立评审数**：3
- **官方结论**：`有条件成立`

## 项目摘要

在 12 种子上对比指数跳跃归并（Galloping/Timsort Merge）与 Two-Way、BinarySearch、SqrtJump 在偏斜（400 vs 40,000）与均衡（10,000 vs 10,000）双工况下的比较次数与耗时。偏斜工况 Galloping 仅 5,409.1 次比较（1.05ms），较 Two-Way（40,268.2 次，3.70ms）减少 86.57%（t=962.9725, p<0.05；注：BinarySearch 5,574 次但因低循环常量耗时 0.69ms 更快）；均衡工况 Galloping 反多 3.31% 比较（20,659.8 vs 19,998.0, t=64.0962, p<0.05）。官方结论：有条件成立。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全覆盖审核：评审员 A/B 均评 PASS，评审员 C 评 PASS_WITH_MINOR（逐比特复现 12 种子均值与配对 t 检验，视觉检查图表清晰无重叠，建议在结论中显式注明偏斜工况下 BinarySearch 在纯 Python 中因更低循环常量耗时 0.69ms 优于 Galloping 的 1.05ms）。
- **V3**：在摘要、README 与批次验收报告中补充 BinarySearch 运行时常量对比说明，保持“有条件成立”官方结论并完成合规校验。

## 权威参照

- [Bentley, J. L. & Yao, A. C. (1976) — An almost optimal algorithm for unbounded searching, Information Processing Letters 5(3):82–87](https://www.sciencedirect.com/science/article/abs/pii/0020019076900715)
- [Peters, T. (2002) — Timsort listsort.txt (CPython Galloping Mode Design)](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
- [Hwang, F. K. & Lin, S. (1972) — A Simple Algorithm for Merging Two Disjoint Linearly Ordered Sets, SIAM J. Comput. 1(1):31–39](https://epubs.siam.org/doi/10.1137/0201004)
