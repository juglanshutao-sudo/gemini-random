# Sandwich Sudoku 4×4 夹心和数独交互与唯一解实验室

- **项目编号**：`sandwich-sudoku-4x4-crust-sum-puzzle-lab--gem108f5--p04`
- **所属批次**：`20270102-gem-108f5`（P04 / 逻辑谜题与组合验证）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成 · 1 名独立评审）

## 项目简介

面向 4×4 夹心数独（1 与 4 之间夹心数字之和约束）的交互网页与 288 合法 4×4 数独全状态穷举求解器（verify_sandwich.py），提供两道经穷举确认 SOLUTIONS=1 的纯夹心/双已知数关卡。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：1 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用独立评审修复：移除 verify_sandwich.py 中未使用的无效死代码字面量 g2 并复验两关卡唯一解。

## 权威参照

- [Cracking The Cryptic: Sandwich Sudoku Rules & Origin](https://crackingthecryptic.com/)
- [Wikipedia: Glossary of Sudoku (Sandwich Sudoku)](https://en.wikipedia.org/wiki/Glossary_of_Sudoku)
- [OEIS A107739: Number of completed 4x4 Sudoku grids (288)](https://oeis.org/A107739)
