# B-Tree (阶数 t) 有序索引引擎与全不变量模糊测试库

- **项目 ID**：`b-tree-order-t-ordered-index-engine--gem73v7--p16`
- **批次 / 槽位**：`20261231-gem-73v7` / `P16`
- **分类**：E · 经典数据结构、算法引擎与工程测试库
- **入口文件**：`btree.py`
- **独立评审人数**：1 名

## 项目简介与实测结果

纯 Python 实现的经典 CLRS 最小度数 t B-Tree 有序键值索引引擎，完整支持节点分裂、前驱/后继替换、兄弟借键与节点合并删除，内置 3,000 步随机插入/更新/删除/范围查询对照模糊测试（每步全树不变量校验，final_len=381）及 5,000 键微基准（插入 6.68 ms / 查询 2.10 ms）。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS（通过）：核验 CLRS 最小度数 t 键数界、叶子等深、有序性及删除借键/合并逻辑在 3,000 步模糊测试下零失败。
- **V3**：保留 V1 稳定核心，补充完整项目元数据、README 与全库目录归档。

## 权威参照（≥ 3 项）

- [Bayer, R. & McCreight, E. (1972) — Organization and Maintenance of Large Ordered Indexes, Acta Informatica 1(3)](https://link.springer.com/article/10.1007/BF00288683)
- [Cormen, T. H. et al. — Introduction to Algorithms (CLRS, 4th ed.), Chapter 18: B-Trees](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Wikipedia — B-tree](https://en.wikipedia.org/wiki/B-tree)
