# DAWG (Minimal Acyclic DFA) Daciuk 线性增量最小化词典自动机引擎

- **项目 ID**: `dawg-minimal-acyclic-dfa-engine--gem111i8--p16`
- **所属批次**: `20270102-gem-111i8`（槽位 `P16`，类别 `E · 经典数据结构与算法引擎`）
- **入口文件**: `dawg.py`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

纯 Python 实现 Daciuk et al. (2000) 排序词典线性时间增量构造最小无环确定有限自动机（DAWG / DAFSA），支持前缀查询、精确成员测试与状态等价类共享。--self-test 在 1,458 词测试集上将 Trie 的 4,648 个节点压缩至 1,109 个 DAWG 状态（压缩比 4.191×，1,782 条转移边），零漏报零误报。

## 运行与自测

```bash
python3 dawg.py --self-test
```

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）给出 MAJOR_FIX 提醒核查 Path 导入；经源码核查第 19 行已包含 from pathlib import Path 且 --self-test 全项通过。
- **V3**: 复查源码导入并复跑 dawg.py --self-test，确认 1,458 词全量成员与压缩率（4.191×）断言通过。

## 权威参照（≥ 3 条）

- [Daciuk, J., Mihov, S., Watson, B. W., & Watson, R. E. (2000) — Incremental Construction of Minimal Acyclic Finite-State Automata (Computational Linguistics, 26(1), 3–16)](https://doi.org/10.1162/089120100561601)
- [Appel, A. W. & Jacobson, G. J. (1988) — The World's Fastest Scrabble Program (Communications of the ACM, 31(5), 572–578)](https://doi.org/10.1145/42411.42420)
- [Hopcroft, J. E., Motwani, R., & Ullman, J. D. (2006) — Introduction to Automata Theory, Languages, and Computation (3rd ed.)](https://infolab.stanford.edu/~ullman/ialc.html)
