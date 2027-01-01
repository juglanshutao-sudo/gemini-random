# Fill-a-Pix (Mosaic) 4×4 九宫格邻域计数逻辑谜题实验室

- **项目编号**：`fillapix-4x4-neighborhood-mosaic-puzzle-lab--gem98v4--p04`（批次 `20270101-gem-98v4` / 槽位 `P04`）
- **类别**：`B` — 唯一解组合逻辑谜题实验室
- **入口文件**：`index.html`
- **独立评审人数**：1 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）

## 简介与核心结果

交互式 4×4 Fill-a-Pix (Mosaic) 九宫格邻域计数谜题实验室，配套穷举求解验证器 verify_fillapix.py，验证内置关卡 FP-1/FP-2 满足 3×3 邻域黑格数约束且全局唯一解（SOLUTIONS=1）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 1 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：独立只读评审 #1（Reviewer A）运行 verify_fillapix.py 复验 FP-1/FP-2 均为 SOLUTIONS=1，并确认前端即时线索冲突高亮无误（PASS）。

## 真实权威参照

- [Conceptis Puzzles: Fill-a-Pix Rules & Solving Techniques](https://www.conceptispuzzles.com/index.aspx?uri=puzzle/fill-a-pix/rules)
- [Simon Tatham's Portable Puzzle Collection: Mosaic](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/mosaic.html)
- [Wikipedia: Fill-a-Pix (Mosaic puzzle)](https://en.wikipedia.org/wiki/Mosaic_(puzzle))
