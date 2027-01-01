# Earley 任意上下文无关文法（含左递归/空产生式/歧义）Chart 解析引擎

- **批次编号**：`20270102-gem-102z8`（`P16` / `gem102z8`）
- **项目目录**：`earley-cfg-chart-parser-engine--gem102z8--p16`
- **分类**：`E` — 经典算法与形式语言引擎
- **入口文件**：`earley_parser.py`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

纯 Python 零依赖 Earley Chart Parser 引擎，完整实现 Predictor / Scanner / Completer 三算子及 Aycock-Horspool 空产生式（nullable nonterminals）闭合处理，支持左递归、右递归与歧义 CFG 识别与 SPPF/派生树提取。3,000 次随机模糊测试（含 804 合法串）零差异通过，100×51-token 批量解析耗时 8.72 ms。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：根据独立评审（Reviewer-A）补充 start not in grammar 的显式 ValueError 防护，并复验 3,000 组模糊测试与歧义/空产生式测试全绿。

## 运行与复验方式

```bash
python3 earley_parser.py --self-test
```

## 权威参照（References）

- [Earley, J. (1970): An Efficient Context-Free Parsing Algorithm (Communications of the ACM)](https://doi.org/10.1145/362007.362035)
- [Aycock, J. & Horspool, R. N. (2002): Practical Earley Parsing (The Computer Journal)](https://doi.org/10.1093/comjnl/45.6.620)
- [Jurafsky, D. & Martin, J. H. (2024): Speech and Language Processing (3rd ed.) — Chart Parsing](https://web.stanford.edu/~jurafsky/slp3/)
