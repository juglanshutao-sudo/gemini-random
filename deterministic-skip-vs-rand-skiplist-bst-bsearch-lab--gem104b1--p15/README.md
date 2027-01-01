# 确定性 1-2-3 跳表 vs 随机跳表/非平衡 BST/静态二分 12 种子探索实验

- **项目 ID**：`deterministic-skip-vs-rand-skiplist-bst-bsearch-lab--gem104b1--p15`
- **批次 / 槽位**：`20270102-gem-104b1` / `P15`
- **分类**：D · 探索研发与对照实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：3
- **官方结论标签**：`有条件成立`
- **基准可视化**：![benchmark_plot](benchmark_plot.png)


## 项目简介

12 种子（n=1,024，Q=400 查询）有序字典查询与最坏尾延迟探索实验：V3 改用 O(1) 显式纵向 down-pointer 遍历（消除检索期 bisect_left 与冗余 lo_key 复比）后，Det-1-2-3-SkipList 在随机插入 (11.46 均值 / 18.58 最坏) 与 85% 半有序插入 (12.50 / 20.42) 上均显著击败随机跳表 (16.39 / 29.50) 与退化的非平衡 BST (29.76 / 105.08)，但仍如理论预期弱于只读静态二分 (9.03 / 10.08)。官方结论：有条件成立。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：3 名独立评审（A=PASS，B=MINOR_FIX，C=MAJOR_FIX）：评审 C 指出原数组实现中 search_comparisons 用 bisect_left 下潜且重复比较 lo_key，违背 O(1) 指针下潜结构；同时图表 y 轴未计入误差线导致 Unbalanced-BST 误差线顶部裁切。
- **V3 修复与复验**：新增线性扫描 finalize_pointers() 构建 O(1) down_idx 纵向指针，彻底移除查询期 bisect_left 与冗余 lo_key 比较；修复双面板 y 轴上限与标签间距，重跑并视觉复查图表零裁切、零重叠。

## 权威参照（≥3）

- [Munro, Papadakis & Sedgewick (1992) — Deterministic Skip Lists (SODA '92)](https://dl.acm.org/doi/10.5555/139404.139478)
- [Pugh, W. (1990) — Skip Lists: A Probabilistic Alternative to Balanced Trees (CACM)](https://doi.org/10.1145/78973.78977)
- [Cormen et al. — Introduction to Algorithms (CLRS, 4th Ed., Balanced Search Structures)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
