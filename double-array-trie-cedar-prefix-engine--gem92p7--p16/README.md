# 双数组前缀树 (Double-Array Trie / Cedar) 紧凑内存前缀检索与冲突重定位引擎

- **项目编号**：`double-array-trie-cedar-prefix-engine--gem92p7--p16`
- **批次号**：`20270101-gem-92p7`（槽位 `P16`）
- **分类**：E — 数据结构、算法与系统引擎
- **入口文件**：`double_array_trie.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目概述与实测结果

实现基于 BASE/CHECK 双数组的动态前缀树引擎，支持节点冲突自动重定位、O(|key|) 精确查词、前缀扫描与删除回收；内置 3,000 次随机模糊等价性测试（vocab=511, array_len=1707, 槽位密度 94.0%, 3,000 次查询耗时 3.15 ms）。

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 1 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：独立子智能体评审一次性 PASS；3,000 次动态插入/查询/前缀检索模糊验证与参考 dict 100% 一致。

## 真实权威参照

- [J. Aoe, An Efficient Digital Search Algorithm by Using a Double-Array Structure (IEEE TSE, 1989)](https://ieeexplore.ieee.org/document/31365)
- [N. Yoshinaga & M. Kitsuregawa, A Self-Adaptive Classifier for Efficient Text-Stream Processing (Cedar Double-Array Trie, COLING 2014)](https://aclanthology.org/C14-1103/)
- [S. Yata et al., Compact Static Double-Array Keeping Character Codes (IPM, 2007)](https://www.sciencedirect.com/science/article/pii/S0306457306000495)
