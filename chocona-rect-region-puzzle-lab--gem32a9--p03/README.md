# Chocona 矩形区域逻辑谜题交互求解与唯一解验证实验室

- **项目编号**：`chocona-rect-region-puzzle-lab--gem32a9--p03`
- **所属批次**：`20261230-gem-32a9`（槽位 `P03`）
- **类别**：`B` — 逻辑谜题与组合算法交互实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

实现 Nikoli 风格 Chocona 逻辑谜题交互盘面与实时规则校验（区域涂黑格数匹配、所有正交涂黑连通块构成实心矩形），附带 verify_chocona.py 穷举证明内置两道 4×4 关卡均满足 SOLUTIONS=1。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #1 运行 verify_chocona.py 复验两道 4×4 关卡唯一解（SOLUTIONS=1 VERIFIED）与规则校验无误，裁定 APPROVE_WITH_MINOR_FIXES。
- **V3 修复复验**：复验 verify_chocona.py 唯一解证明与 index.html 语法通过。

## 权威参照

- [Nikoli — Chocona Rules](https://www.nikoli.co.jp/en/puzzles/chocona/)
- [Puzz.link — Chocona Online Player](https://puzz.link/rules.html?chocona)
- [Wikipedia — Nikoli Logic Puzzles](https://en.wikipedia.org/wiki/Nikoli)
