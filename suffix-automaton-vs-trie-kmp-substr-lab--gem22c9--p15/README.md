# 探索研发：高频子串存在性查询在线 KMP vs 离线后缀自动机 (SAM) vs 定长哈希索引摊销基准实验室

- **项目 ID**：`suffix-automaton-vs-trie-kmp-substr-lab--gem22c9--p15`
- **所属批次**：`20261230-gem-22c9`（槽位 `P15`）
- **分类**：E — 探索性算法与基准研究
- **定位与评审**：探索研发（3 名独立评审，官方结论：`成立`）
- **入口文件**：`sam_substr_lab.py`

## 项目简介

12 种子可复现实验在长文本（T=4000, m=12）低频（Q=5）与高频（Q=400 DNA/周期文本）场景下对比在线 KMP、线性构造后缀自动机（SAM）与定长 k-gram 哈希索引的端到端建表摊销交叉点。

## 运行与验证

运行 `python3 sam_substr_lab.py --self-test` 或 `python3 sam_substr_lab.py` 复现 12 种子基准与图表。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审确认 SAM _extend 克隆状态逻辑与 ≤2n-1 状态上界、KMP LPS 及结论「成立」全部准确，并建议在 FixedLenHashIndex.contains 校验模式长度等于 k、修正文件头注释及优化左图图例防遮挡。
- **V3**：补齐定长索引长度校验、修正注释并调整左图图例位置至 upper left 后重跑 12 种子基准并视觉复核 V3 图表：Q=400 DNA/周期文本 SAM 总耗时较 KMP 分别加速 12.84× 与 34.43×（H1 通过，纯查询仅 0.592 ms）；Q=5 时 KMP 较 SAM 快 4.36×（H2 通过）；定长查询哈希索引较 SAM 总耗时快 10.17×（H3 通过），官方结论确认「成立」。

## 权威参照

- [Blumer et al. (1985) — The Smallest Automaton Recognizing the Subwords of a Text (Theoretical Computer Science 40)](https://www.sciencedirect.com/science/article/pii/0304397585901574)
- [CP-Algorithms — Suffix Automaton](https://cp-algorithms.com/string/suffix-automaton.html)
- [Knuth, Morris & Pratt (1977) — Fast Pattern Matching in Strings (SIAM J. Comput.)](https://epubs.siam.org/doi/10.1137/0206024)
