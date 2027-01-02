# Loute 4×4 十字可视连通逻辑谜题与穷举唯一解实验室

- **项目编号**：`loute-4x4-cross-puzzle-lab--gem115n2--p03`
- **所属批次**：`20270102-gem-115n2`（Slot `P03`）
- **类别**：B. 逻辑谜题与组合验证实验室
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体

## 项目摘要

交互式 4×4 Loute/Kuromasu 风格十字可视数与白格连通逻辑谜题，内置 2¹⁶ 全空间穷举求解器及 Python 独立验证脚本，关卡 LT-1 与 LT-2 均经验证存在严格唯一解。

## 复现与验证

```bash
python3 verify_loute.py
```

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审 A 意见：将前端求解按钮文案由「回溯求解」更正为「穷举求解」以与 solveExhaustive 实现完全一致，并重跑 verify_loute.py 复验通过（LT-1/LT-2 均为 SOLUTIONS=1）。

## 权威参照（≥3）

- [Nikoli — Kuromasu (Where is Black Cells) Official Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/where_is_black_cells/)
- [Kölker, J. (2012) — Kurodoko is NP-complete, Journal of Information Processing 20(3): 694–706](https://doi.org/10.2197/ipsjjip.20.694)
- [Simon Tatham's Portable Puzzle Collection — Range (Kuromasu)](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/range.html)
