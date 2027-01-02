# P03 · Diagonal Latin Square 4×4 对角拉丁方逻辑谜题与唯一解验证实验室

- **项目 ID**: `latin-square-4x4-diagonal-clue-puzzle-lab--gem113k0--p03`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `B` — 离散逻辑谜题与精确求解验证
- **入口文件**: `index.html`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `1`

## 项目简介

交互式 4×4 对角拉丁方（每行、每列及两条主对角线均含 1–4 唯一排列）逻辑谜题网页与全空间回溯验证器，2 道 3 提示关卡（DLS-1/DLS-2）经穷举严格唯一解（SOLUTIONS=1）。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）给出 PASS：2 道关卡全空间穷举均严格唯一解；建议 checkBoard 启用已定义的 full={1,2,3,4} 集合校验格值域。
- **V3**: 重构 checkBoard 使用 isExact1to4 严格校验每行、每列、双对角线元素均属于 {1,2,3,4}，Node VM 越界回归测试通过。

## 权威参照（≥3）

- [Wolfram MathWorld — Diagonal Latin Square](https://mathworld.wolfram.com/DiagonalLatinSquare.html)
- [OEIS A274171 — Number of Diagonal Latin Squares of Order n](https://oeis.org/A274171)
- [Knuth, D. E. — Dancing Links (DLX Exact Cover)](https://arxiv.org/abs/cs/0011047)
