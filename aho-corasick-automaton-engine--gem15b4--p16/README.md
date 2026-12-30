# Zero-Dependency Aho-Corasick Multi-Pattern Automaton Engine

- **项目编号**：`aho-corasick-automaton-engine--gem15b4--p16`（批次 `20261230-gem-15b4` / 槽位 `P16`）
- **分类**：G · 算法引擎与数据结构
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`aho_corasick_engine.py`

## 简介
Zero-dependency Python Aho-Corasick (1975) finite-state multi-pattern matching engine using BFS failure links and true O(1) dictionary-suffix links (`dict_suffix`) for genuine O(N + M + Z) time and O(M) space overlapping search, verified against naive search on classic, nested ('a'*1..200), random fuzz, and 400-pattern throughput benchmarks.

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：Replaced eager outputs.extend(...) (which risked O(k^2) memory on nested patterns) with true O(M)-space dict_suffix links + terminal_pat per state, and added a nested 'a'*1..200 stress test verifying 201 states and 20,100 exact matches.

## 权威参考
- [Aho, A. V. & Corasick, M. J. (1975) Efficient String Matching: An Aid to Bibliographic Search — CACM](https://doi.org/10.1145/360825.360855)
- [Gusfield, D. (1997) Algorithms on Strings, Trees, and Sequences — Cambridge University Press](https://doi.org/10.1017/CBO9780511574931)
- [Navarro, G. & Raffinot, M. (2002) Flexible Pattern Matching in Strings — Cambridge University Press](https://doi.org/10.1017/CBO9781316135228)
