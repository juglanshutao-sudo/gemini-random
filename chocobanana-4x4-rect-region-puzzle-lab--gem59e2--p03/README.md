# Chocobanana 4×4 矩形/非矩形连通区谜题与唯一解实验室

- **项目 ID**：`chocobanana-4x4-rect-region-puzzle-lab--gem59e2--p03`
- **所属批次**：`20261231-gem-59e2`（P03）
- **分类**：B · 纸笔逻辑谜题与唯一解求解验证实验室
- **入口文件**：`index.html`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

实现 Nikoli 风格 Chocobanana 4×4 交互式逻辑谜题（黑格连通区必须为矩形、白格连通区不得为矩形，数字提示所在连通区面积）及 Python 完备回溯求解验证器 `verify_chocobanana.py`，两道内置关卡 CB-1/CB-2 均经穷举证实唯一解。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS：独立运行 `verify_chocobanana.py` 验证 CB-1/CB-2 均为严格唯一解（SOLUTIONS=1），交互校验逻辑与求解器一致。
- **V3**：复跑 `verify_chocobanana.py` 确认 CB-1（黑格 [0,1,2,4,5,6]）与 CB-2（黑格 [0,1,3,4,5,7,8,9]）唯一解校验全部通过。

## 权威参照（≥ 3 项）

- [Puzz.link — Chocobanana Rules & Puzzle Archive](https://puzz.link/rules.html?cbanana)
- [GMPuzzles — Chocobanana Logic Puzzle Rules](https://www.gmpuzzles.com/blog/chocobanana-rules-and-info/)
- [Nikoli — Pencil Puzzle Design Standards](https://www.nikoli.co.jp/en/puzzles/)
