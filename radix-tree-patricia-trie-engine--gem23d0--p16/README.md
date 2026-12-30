# Radix Tree（Patricia Trie）压缩前缀映射引擎 (`P16`)

- **批次**：`20261230-gem-23d0` · **类别**：`D` (核心数据结构与算法引擎) · **入口**：`radix_tree.py`
- **独立评审数**：1 · **状态**：已完成 (`V3`)

## 简介

完整压缩基数树引擎，支持边分裂插入、路径合并删除、最长前缀匹配（LPM）、字典序前缀范围扫描、None 值区分及严格 Patricia 压缩不变量校验，内置 1,500 步差分自测。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：独立评审 #2 执行 5,000 步随机差分模糊测试（含空键、None 值、Unicode、NUL 字节、重复删除与彻底清空至 1 节点），全部压缩不变量与查询结果 100% PASS。
- **V3 修复与复验**：保留经 5,000 步独立模糊测试验证的引擎实现与自测套件，完成归档。

## 权威参照

- [D. R. Morrison (1968) — PATRICIA—Practical Algorithm To Retrieve Information Coded in Alphanumeric (JACM 15(4))](https://dl.acm.org/doi/10.1145/321479.321481)
- [Wikipedia — Radix Tree (Compact Prefix Tree)](https://en.wikipedia.org/wiki/Radix_tree)
- [Linux Kernel Documentation — Radix Tree / XArray](https://docs.kernel.org/core-api/xarray.html)
