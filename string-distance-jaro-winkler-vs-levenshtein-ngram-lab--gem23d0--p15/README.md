# 模糊字符串匹配：Levenshtein vs Damerau-OSA vs Jaro-Winkler vs Bigram 实验室 (`P15`)

- **批次**：`20261230-gem-23d0` · **类别**：`E` (探索研发与算法实证实验) · **入口**：`experiment.py`
- **独立评审数**：3 · **状态**：已完成 (`V3`)
- **官方结论**：`部分成立`

## 简介

12 种子对比 4 种字符串相似度在相邻换位、保前缀尾部错拼与词序颠倒三类噪声下的 Top-1 召回率与耗时。前两类存在天花板效应（Lev 已达 98.89%/99.44%，H1/H2 未达 +5pp 阈值否证），但词序颠倒下 Bigram Jaccard 达 98.33% 领先 Jaro-Winkler（13.06%）+85.27pp（H3 成立）；官方结论：部分成立。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：3 名独立评审确认全部教材向量与 12 种子复现精确无误、图表清晰，诚实揭示天花板效应；评审 #3 备注采用简化无阈值 Winkler 加权及 OSA 定义。
- **V3 修复与复验**：在文档与注释中明示 OSA（受限编辑距离）与无阈值 Winkler 变体边界，维持诚实结论「部分成立」。

## 权威参照

- [W. E. Winkler (1990) — String Comparator Metrics and Enhanced Decision Rules in the Fellegi-Sunter Model](https://files.eric.ed.gov/fulltext/ED325505.pdf)
- [V. I. Levenshtein (1966) — Binary codes capable of correcting deletions, insertions, and reversals](https://en.wikipedia.org/wiki/Levenshtein_distance)
- [F. J. Damerau (1964) — A technique for computer detection and correction of spelling errors (CACM)](https://dl.acm.org/doi/10.1145/363958.363994)
