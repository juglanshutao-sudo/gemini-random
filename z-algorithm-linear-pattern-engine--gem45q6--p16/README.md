# Gusfield Z-Algorithm 线性时间模式匹配引擎与基准器

- **项目编号**：`z-algorithm-linear-pattern-engine--gem45q6--p16`（Batch `20261231-gem-45q6` / `P16`）
- **分类**：E — 经典算法引擎与零依赖命令行工具
- **入口文件**：`z_algo.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

零依赖 Python Gusfield Z-Algorithm 线性 O(n+m) 模式匹配引擎，采用整数哨兵 -1 彻底杜绝 Unicode 与 NUL 字节冲突，经 40 组随机压力测试验证与朴素匹配完全一致，并在病态重复文本（n=40001, m=801）上实测 7.48ms vs 951.18ms（127.2× 加速）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V2 独立评审 #2 通过（PASS），全量 Unicode 与 NUL 字节边界测试通过；V3 按建议清理未使用的 import sys 并复验 --self-test PASS（n=40001, m=801 实测 127.2× 加速）。

## 权威参考（≥3）

- [D. Gusfield, Algorithms on Strings, Trees, and Sequences (Cambridge University Press, 1997)](https://www.cambridge.org/core/books/algorithms-on-strings-trees-and-sequences/)
- [CP-Algorithms: Z-function and its calculation](https://cp-algorithms.com/string/z-function.html)
- [T. H. Cormen et al., Introduction to Algorithms (MIT Press, String Matching)](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
