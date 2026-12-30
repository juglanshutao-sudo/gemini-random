# Yajilin（矢印林）4×4 箭头计数与单回路谜题实验室

- **项目编号**：`yajilin-4x4-arrow-loop-puzzle-lab--gem44p5--p04`（Batch `20261231-gem-44p5` / `P04`）
- **分类**：B — 唯一解组合逻辑谜题与求解器实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

融合非相邻涂黑、箭头方向黑格计数与单闭合正交回路三大约束的 4×4 Yajilin 交互谜题，含两道经 verify_yajilin.py 穷举验证唯一解（SOLUTIONS=1）且全部箭头指向盘面内部的关卡。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V2 独立评审 #1 直接通过（PASS）；verify_yajilin.py 确认 YJ-1 与 YJ-2 均严格唯一解（SOLUTIONS=1）且所有箭头提示有效指向网格内部。

## 权威参考（≥3）

- [Nikoli Official: Yajilin Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/yajilin/)
- [Wikipedia: Yajilin (Logic Puzzle & NP-Completeness)](https://en.wikipedia.org/wiki/Yajilin)
- [Janko Logic Puzzles: Yajilin Specification](https://www.janko.at/Raetsel/Yajilin/index.htm)
