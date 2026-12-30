# P03 — Tatamibari 榻榻米矩形分割逻辑谜题与唯一解验证实验室

- **项目 ID**：`tatamibari-region-shape-puzzle-lab--gem34c1--p03`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`B`（逻辑谜题求解与唯一解验证）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

实现 Nikoli 风格 Tatamibari 逻辑谜题交互棋盘与 Python 精确回溯验证器（verify_tatamibari.py），强制每矩形仅含 1 个形状符号（+/−/|）且禁止 4 矩形共顶点，两套 4×4 关卡均经 SOLUTIONS=1 唯一解验证。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #1 核验两套关卡 SOLUTIONS=1 与前端规则判定完全一致，指出 LEVELS[1] 存在两段被后续旋转 IIFE 覆盖的冗余字面量（MINOR）。
- **V3**：V3 清理冗余 LEVELS[1] 字面量定义，复验 verify_tatamibari.py（2/2 SOLUTIONS=1）与 Node vm.Script 通过。

## 权威参照

- [Nikoli — Tatamibari Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/tatamibari/)
- [Puzz.link — Tatamibari Online Rules](https://puzz.link/rules.html?tatamibari)
- [Adler, A. et al. (2020) — Tatamibari is NP-complete, FUN 2020](https://arxiv.org/abs/2003.08331)
