# Araf 4×4 区间面积分隔逻辑谜题实验室

- **项目编号**：`araf-4x4-between-region-puzzle-lab--gem45q6--p03`（Batch `20261231-gem-45q6` / `P03`）
- **分类**：B — 唯一解组合逻辑谜题与求解器实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

经典 Araf 区间面积分隔逻辑谜题 4×4 交互沙盒，内置两道经 verify_araf.py 穷举验证严格唯一解（SOLUTIONS=1）的 5 区域关卡与实时连通性/区间面积检验。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V2 独立评审 #1 直接通过（PASS）；verify_araf.py 复验 ARAF-1 与 ARAF-2 均严格唯一解（SOLUTIONS=1）且前后端线索完全一致。

## 权威参考（≥3）

- [Logic Masters / Janko: Araf Puzzle Rules](https://www.janko.at/Raetsel/Araf/index.htm)
- [GMPuzzles: Araf Rules & Logic Examples](https://www.gmpuzzles.com/blog/araf-rules-and-info/)
- [D. E. Knuth, TAOCP Vol. 4B: Combinatorial Backtracking](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
