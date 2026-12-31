# Arne Andersson AA-Tree 自平衡二叉搜索树引擎

- **批次与槽位**：`20270101-g44e` / `P16`（分类 `G`）
- **入口文件**：`src/aa_tree.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查状态**：`not_applicable_library_engine`

## 项目概述

零依赖纯 Python 实现 Arne Andersson（1993）AA-Tree 自平衡二叉搜索树，通过简洁的 `skew` 与 `split` 两大原语维护右倾红黑树等价不变量，支持插入、删除、前驱/后继查询、闭区间范围检索与严格结构不变量校验器。

## 核心机制与 V2 整改亮点

V2 修复 `verify_invariants()` 使用 `assert` 语句在 Python `-O` 优化模式下被静默剥离的缺陷（R5 P2），改为显式抛出 `ValueError` 并通过 `python3 -O` 实测验证，同时完成万级随机增删压力测试。

## 实测结论与关键能力

- **不变量保障**：完整校验 5 条 AA-Tree 核心不变量（叶节点层级为 1、左子层级严格小于父节点、右子层级不大于父节点、右孙层级严格小于祖父、层级 >1 的节点必有两个子节点），且在 `python3 -O` 下依然生效。
- **功能完整**：支持 `insert`、`delete`、`contains`、`predecessor`、`successor`、`range_query` 与有序遍历。

## 真实参照项目与差距分析

- **[Arne Andersson (1993) Balanced Search Trees Made Simple / python-sortedcontainers](https://github.com/grantjenks/python-sortedcontainers)**：展示简化自平衡树在工程实现中的低代码复杂度优势；本项目完整实现 5 条 AA-Tree 层级不变量检验。
- **[GCC `libstdc++` Red-Black Tree](https://github.com/gcc-mirror/gcc)**：传统红黑树需要多达十余种旋转着色分支；本项目以 `skew` + `split` 两个原语实现等价平衡性能。
- **[CPython Collections](https://github.com/python/cpython)**：标准库缺少内置有序平衡树；本项目提供支持范围查询、前驱/后继与 `-O` 安全自检的纯 Python AA-Tree。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
