# O(n) Manacher 回文与 Z 算法字符串匹配/周期性引擎

- **项目编号**：`manacher-z-algo-palindrome-engine--gem31f8--p16`（Batch `20261230-gem-31f8` / `P16`）
- **类别**：`D` — 确定性算法引擎与差分验证实验室
- **状态**：`已完成 (V3)` | **入口**：`string_match_engine.py`
- **独立评审**：1 名只读独立子智能体评审

## 简介
纯 Python 精确线性时间 O(n) 字符串算法引擎，集成 Manacher 奇偶回文半径、最长回文子串、回文子串总数、Z 数组、无哨兵冲突 Unicode 模式匹配（整数码点 + -1 哨兵）、全 Border 列表与最短周期计算，经 1,511 组随机/边界（含 CJK、Emoji、内嵌 NUL、斐波那契词）差分预言机校验及 n=50,000 线性性能验证。

## 真实验证记录
- `python3 string_match_engine.py --self-test -> 1511 differential checks + n=50,000 OK`

## V0–V3 迭代日志
- V0: 规划 Manacher 回文与 Z 算法 Border/周期性线性引擎及差分验证预言机。
- V1: 实现全部线性时间接口、无哨兵冲突 Unicode 匹配与 1,511 组差分测试。
- V2: 独立评审员 #2 独立执行全量自测并审计码点哨兵与边界条件，给出 PASS（0 缺陷）。
- V3: 复跑 --self-test 确认 1,511 组差分测试与 n=50,000 线性验证全通过。

## 权威参照
- G. Manacher, A New Linear-Time On-Line Algorithm for Finding the Smallest Initial Palindrome of a String, JACM (1975)
- D. Gusfield, Algorithms on Strings, Trees, and Sequences, Cambridge University Press (1997)
- CP-Algorithms: Manacher's Algorithm & Z-Function Reference
