# 高阶 B+ 树（Order-M）叶子链表范围索引与全量删改查引擎

- **项目 ID**: `bplustree-order-m-range-index-engine--gem114m1--p16`
- **所属批次**: `20270102-gem-114m1`（槽位 `P16`）
- **分类**: E. 核心数据结构与存储算法引擎
- **当前状态**: 已完成（`V3`，独立评审 1 份）

## 简介与核心验证

纯 Python 完整高阶 B+ 树索引引擎，支持自定义阶数 Order-M、插入分裂、删除借键/合并、叶子双向顺序链表 O(log_M N + K) 范围扫描及全树结构不变量验证；内置 2×3,000 步随机增删改查对比 Oracle 字典模糊测试与 5,000 键性能基准。

## 运行与验证

```bash
python3 bplustree.py
```

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 1 名独立只读子智能体评审。
- **V3**: 独立评审 #1 核验分裂、借键/合并、叶子链表完整性与 2×3,000 步 Oracle 模糊测试零缺陷（PASS），bplustree.py 复验通过（5,000 键插入 7.35 ms，500 次范围查询 1.83 ms）。

## 权威参照

- [Comer, D. (1979) — The Ubiquitous B-Tree, ACM Computing Surveys 11(2): 121–137](https://doi.org/10.1145/356770.356776)
- [Bayer, R. & McCreight, E. (1972) — Organization and Maintenance of Large Ordered Indexes, Acta Informatica 1: 173–189](https://doi.org/10.1007/BF00288683)
- [CMU 15-445 Database Systems — B+Tree Indexes Lecture Notes](https://15445.courses.cs.cmu.edu/)
