# AA Tree (Andersson) 平衡二叉搜索树引擎与 5 条层级不变式验证器

- **批次 / 槽位**：`20261231-gem-50v2` / `P16`
- **类别**：E · 高级数据结构与算法引擎
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`aa_tree.py`

## 简介
零依赖实现 Arne Andersson (1993) AA Tree（仅用 skew 与 split 两个核心操作维护右倾红黑树等价平衡），2,000 顺序键插入耗时 4.53 ms、树高 16 ≤ 21，并通过 3,000 步随机增删改差分测试与周期性 5 条层级不变式校验。

## V3 独立评审修复与复验
在 3,000 步随机差分测试循环中增加每 150 步周期性 verify_invariants() 校验，杜绝瞬态不变式违规被掩盖。

## 权威参照
- [Andersson (1993) — Balanced Search Trees Made Simple, WADS 1993 LNCS 709](https://doi.org/10.1007/3-540-57155-8_236)
- [Weiss — Data Structures and Algorithm Analysis in C++ (AA Trees)](https://users.cs.fiu.edu/~weiss/)
- [Wikipedia — AA Tree](https://en.wikipedia.org/wiki/AA_tree)
