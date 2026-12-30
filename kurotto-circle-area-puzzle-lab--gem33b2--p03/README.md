# P03 — Kurotto 圆圈连通黑格面积逻辑谜题与唯一解验证实验室

- **项目 ID**：`kurotto-circle-area-puzzle-lab--gem33b2--p03`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`B`（逻辑谜题求解与唯一解验证）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

实现 Nikoli 风格 Kurotto 逻辑谜题交互棋盘与 Python 精确回溯求解器（verify_kurotto.py），要求每个数字圆圈四邻域所接触的独立黑格连通块面积总和严格等于圆圈数值，两套 4×4 关卡均经 SOLUTIONS=1 唯一解穷举验证。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #1 核验 BFS 连通块去重计数逻辑与 verify_kurotto.py 两关 SOLUTIONS=1 唯一解证明，确认无歧义。
- **V3**：复验 verify_kurotto.py 穷举输出与前端 Node vm.Script 语法全部通过。

## 权威参照

- [Nikoli — Kurotto Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/kurotto/)
- [Puzz.link — Kurotto Online Rules & Editor](https://puzz.link/rules.html?kurotto)
- [Grandmaster Puzzles — Kurotto](https://www.gmpuzzles.com/blog/category/objectplacement/kurotto/)
