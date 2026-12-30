# P04 — Usowan 区域说谎者提示逻辑谜题与唯一解验证实验室

- **项目 ID**：`usowan-liar-clue-puzzle-lab--gem34c1--p04`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`B`（逻辑谜题求解与唯一解验证）
- **入口文件**：`index.html`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

实现 Nikoli 风格 Usowan 逻辑谜题交互棋盘与 verify_usowan.py 穷举验证器：黑格互不相邻、白格四连通、每个 2×2 区域内恰好 1 个数字提示说谎，两套 4×4 关卡均通过 SOLUTIONS=1 穷举证明。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`index.html`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #1 全面复验 2^8=256 穷举空间、两套关卡 SOLUTIONS=1 与 HTML 规则完全一致，直接评定 PASS。
- **V3**：复验 verify_usowan.py 与前端 Node vm.Script 语法全部通过。

## 权威参照

- [Nikoli — Usowan Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/usowan/)
- [Puzz.link — Usowan Rules & Editor](https://puzz.link/rules.html?usowan)
- [Grandmaster Puzzles — Usowan](https://www.gmpuzzles.com/blog/category/shading/usowan/)
