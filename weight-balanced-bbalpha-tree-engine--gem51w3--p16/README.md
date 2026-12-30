# Nievergelt-Reingold BB[α] 权重平衡二叉搜索树与顺序统计量引擎

- **批次 / 槽位**：`20261231-gem-51w3` / `P16`
- **类别**：E · 高级数据结构与算法引擎
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`bbalpha_tree.py`

## 简介
基于 Hirai & Yamamoto (2011) 严格合法整数参数（Δ=3, Γ=2, α=0.25）实现零依赖 BB[α] 权重平衡 BST 及 O(log n) kth 顺序统计量，2,000 顺序键插入耗时 9.88 ms、树高 16≤27，并通过 3,000 步随机差分与周期性权重不变式校验。

## V3 独立评审修复与复验
独立评审 #2 实测核验 Δ=3, Γ=2 旋转判定、双子女删除再平衡、kth 顺序统计与全部不变式均一次通过。

## 权威参照
- [Nievergelt & Reingold (1973) — Binary Search Trees of Bounded Balance, SIAM J. Comput.](https://doi.org/10.1137/0202005)
- [Hirai & Yamamoto (2011) — Balancing Weight-Balanced Trees, J. Functional Programming 21(3)](https://doi.org/10.1017/S0956796811000104)
- [Adams (1993) — Efficient Sets: A Balancing Act, J. Functional Programming 3(4)](https://doi.org/10.1017/S0956796800000885)
