# Crit-Bit Tree（D. J. Bernstein 压缩二进制前缀树）零依赖引擎

- **项目编号**：`critbit-radix-tree-engine--gem60f3--p16`（20261231-gem-60f3 · P16）
- **所属类别**：F · 核心数据结构与高性能算法引擎
- **入口文件**：`critbit.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：已完成（V3）

## 项目简介

纯 Python 零依赖实现 D. J. Bernstein 经典 Crit-Bit Tree（遵循无空字节 NUL-free C 字符串语义），支持 O(|key|) 精确查找、插入、删除、有序遍历与高效前缀扫描，内置 3,000 步随机差分模糊测试、NUL 字节边界防护与 2,000 键微基准。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 A 评定 FAIL（1 项阻塞缺陷）：插入含尾随 `\x00` 的字节键（如 `b''` 与 `b'\x00'`）时因 `diff == 0` 触发 `1 << (0 - 1)` 的 `ValueError: negative shift count` 崩溃。
- **V3（修复复验）**：在 `_to_bytes` 中显式执行 D. J. Bernstein C-string 无 NUL 字节约束并抛出清晰的 `ValueError`，更新类文档说明并在 `self_test()` 增加 NUL 键回归测试；3,000 步模糊测试与 2k 微基准（insert 6.55ms / lookup 2.63ms）全部通过。

## 复验结果

运行 `python3 -W default critbit.py` 通过：`CRITBIT SELF-TEST PASS: fuzz=3000 steps, len=231, nul_guard=OK, insert2k_ms=6.55, lookup2k_ms=2.63`。

## 权威参照（≥3）

- [Bernstein, D. J. — Crit-bit trees (cr.yp.to)](https://cr.yp.to/critbit.html)
- [Langley, A. (2008) — Crit-bit trees: Annotated C implementation & walkthrough](https://www.imperialviolet.org/2008/09/29/critbit-trees.html)
- [Morrison, D. R. (1968) — PATRICIA: Practical Algorithm To Retrieve Information Coded in Alphanumeric, JACM 15(4):514–534](https://dl.acm.org/doi/10.1145/321479.321481)
