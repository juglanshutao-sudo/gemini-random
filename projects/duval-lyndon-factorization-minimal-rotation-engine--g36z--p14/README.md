# Duval Lyndon 分解与线性时间最小循环表示引擎

- **批次与槽位**：`20261231-g36z` / `P14`
- **类别**：`E`（探索研发：`False`，真实需求：`False`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/duval.py`

## 项目简介

纯 Python O(n) 线性时间 Duval 算法引擎，实现字符串唯一 Lyndon 分解、最小/最大字典序循环移位、Booth 等价交叉校验与循环同构判定，并提供完整命令行工具与回归测试。

## 核心机制与 V2 整改亮点

严格维护 Duval 三指针不变量（i, j, k），在单次扫描中输出非递增序列的 Lyndon 词列表，并通过 `s + s` 定位最后跨越中点的 Lyndon 因子起始位以 O(n) 求解字典序最小循环表示。

## 快速运行与复验

```bash
PYTHONPATH=. python3 -m unittest discover -s tests
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://github.com/rapidfuzz/RapidFuzz
- https://github.com/numpy/numpy
- https://github.com/grantjenks/python-sortedcontainers

**差距分析**：RapidFuzz 聚焦编辑距离与模糊匹配，SortedContainers 聚焦有序容器，Python 生态缺少轻量零依赖、带性质不变量校验与循环同构 API 的 Duval Lyndon 算法库。

## 真实需求证据

- N/A（探索/基础算法/交互类项目）

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查**：`not_applicable_cli_engine`
- **整改结论**：R5 核验 Duval 线性时间分解、空串/全同字符/Unicode 边界与暴力最小旋转交叉校验均无 P0/P1 缺陷，单元测试全通过。
