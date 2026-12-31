# Thermo Sudoku (温度计 4×4 拉丁方数独) 唯一解谜题实验室

- **项目编号**：`thermo-4x4-latin-sudoku-puzzle-lab--gem80c5--p04`（批次 `20270101-gem-80c5` / 槽位 `P04`）
- **类别**：Category B | **探索项目**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`index.html / verify_thermo.py`

## 项目简介
4×4 温度计数独交互实验室与全空间（288 合法 4×4 数独盘面）唯一解校验器，内置 TH-1 与 TH-2 两道经穷举验证的唯一解（SOLUTIONS=1）关卡，SVG 渲染温度计球泡与严格递增路径，实时检测行/列/宫与递增违例。

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 1 名评审员）。
- **V3**：Reviewer-A 审阅结论 PASS → V3 复跑 verify_thermo.py 确认 288 合法盘面中 TH-1/TH-2 均为 SOLUTIONS=1，Node VM 语法检查通过。

## 权威参照（≥ 3 项）
- [Cracking the Cryptic — Thermo Sudoku Rules & Solving Guide](https://crackingthecryptic.com/)
- [SudokuWiki — Variant Sudoku & Thermo Constraints](https://www.sudokuwiki.org/)
- [Wikipedia — Sudoku Variants (Thermometer Sudoku)](https://en.wikipedia.org/wiki/Glossary_of_Sudoku)
