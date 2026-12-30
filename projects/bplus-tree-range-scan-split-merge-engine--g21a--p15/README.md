# B+ 树分裂删除与范围扫描存储引擎

- **批次 / 槽位**: `20261230-g21a` / `P15`
- **分类**: `G` ｜ **探索研发**: `False` ｜ **真实需求**: `False`
- **入口**: `src/bplus_tree.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `not_applicable_cli_only`

## 简介

纯 Python 实现的 B+ 树索引引擎，支持按键插入分裂、删除重平衡、基于叶子链表的有序范围扫描及严格叶子链完整性校验。

## 核心机制

新增 delete() 删除操作并强化 check_invariants() 对比 DFS 叶子序列与 next 链表指针，杜绝断链漏洞。

## V2 基准与测试结果

80 键随机插入、范围扫描、删除与人为断链检出全部通过单测。

## V2 独立对抗评审整改摘要

- 实现 delete() 键删除并维持平衡树结构。
- 强化 check_invariants() 验证叶子 next 链表顺序与深度一致性。

## 参考项目与文献

- https://www.emerald.com/ftdbs/article/3/4/203/1330362/Modern-B-Tree-Techniques
- https://artefacts-discovery.researcher.life/full_text_files/DA-2/c9/c940caa40ffc3019ab3b9a8a081bacbd/full_text/wVPoxkabgWTzfMVe1vmqQJ65bJk2URZ2fYwm65jM%2Brk%3D.pdf
- https://learnalgorithms.dev/concepts/advanced-data-structures/references
- https://api.flix.dev/BPlusTree.html
