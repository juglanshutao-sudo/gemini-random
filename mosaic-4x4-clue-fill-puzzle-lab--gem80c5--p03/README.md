# Mosaic (扫雷涂黑) 4×4 唯一解逻辑谜题实验室

- **项目编号**：`mosaic-4x4-clue-fill-puzzle-lab--gem80c5--p03`（批次 `20270101-gem-80c5` / 槽位 `P03`）
- **类别**：Category B | **探索项目**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`index.html / verify_mosaic.py`

## 项目简介
4×4 Mosaic (Fill-a-Pix) 逻辑涂黑谜题交互实验室与穷举唯一解校验器，内置 MS-1 与 MS-2 两道经 2^16=65,536 状态穷举验证的唯一解（SOLUTIONS=1）关卡，支持实时 3×3 邻域黑格计数冲突高亮与自动求解。

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 1 名评审员）。
- **V3**：Reviewer-A 审阅结论 PASS → V3 复跑 verify_mosaic.py 确认 MS-1/MS-2 均为 SOLUTIONS=1，Node VM 语法检查通过。

## 权威参照（≥ 3 项）
- [Simon Tatham's Portable Puzzle Collection — Mosaic](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/mosaic.html)
- [Conceptis Puzzles — Fill-a-Pix Rules & Techniques](https://www.conceptispuzzles.com/index.aspx?uri=puzzle/fill-a-pix/rules)
- [Wikipedia — Fill-a-Pix / Mosaic Logic Puzzle](https://en.wikipedia.org/wiki/Mosaic_(puzzle))
