# Eertree（回文树 / Palindromic Tree）线性时间在线回文统计引擎

- **项目编号**：`eertree-palindromic-tree-engine--gem32a9--p16`
- **所属批次**：`20261230-gem-32a9`（槽位 `P16`）
- **类别**：`B` — 逻辑谜题与组合算法交互实验室
- **入口文件**：`eertree_engine.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

严格实现 Rubinchik & Shur (2015) 均摊 O(1) 在线 Eertree（偶根 len=0、奇根 len=-1），支持不同回文子串计数、最长回文提取及逆拓扑频次传播，经 1510 组随机串差分 Oracle 对拍与 n=50,000 线性压测验证通过。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #2 确认 Eertree 均摊 O(1) 构造与幂等逆拓扑传播完全正确，裁定 APPROVE（含 2 项 MINOR 清理：移除冗余 _propagated 属性并校验 add_char 单字符输入）。
- **V3 修复复验**：V3 移除死属性 _propagated 并增加 len(ch)==1 边界校验，复验 --self-test 1510 组差分对拍与 n=50,000 压测通过。

## 权威参照

- [Rubinchik, M. & Shur, A. M. (2015) — EERTREE: An Efficient Data Structure for Processing Palindromes in Strings](https://arxiv.org/abs/1506.04862)
- [CP-Algorithms — Palindromic Tree (Eertree)](https://cp-algorithms.com/string/eertree.html)
- [Manacher, G. (1975) — A New Linear-Time On-Line Algorithm for Finding the Smallest Initial Palindrome, JACM](https://doi.org/10.1145/321892.321896)
