# Five Cells 4×4 聚格边界逻辑谜题与唯一解验证实验室

- **项目编号**：`five-cells-4x4-polyomino-edge-puzzle-lab--gem92p7--p03`
- **批次号**：`20270101-gem-92p7`（槽位 `P03`）
- **分类**：B — 逻辑谜题与组合求解器
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目概述与实测结果

基于 nikoli/puzz.link 风格 Five Cells 边界数提示规则的 4×4 交互逻辑谜题，附带精确回溯求解器 verify_fivecells.py（枚举全部 117 种规范划分并严格证明内置谜题 FC-1、FC-2 唯一解）。

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 1 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：独立子智能体评审一次性 PASS；verify_fivecells.py 精确验证 117 种规范划分与 FC-1/FC-2 唯一解，前端交互与胜负判据一致。

## 真实权威参照

- [Puzz.link — Five Cells Rules & Generator Reference](https://puzz.link/rules.html?fivecells)
- [D. E. Knuth, Dancing Links (Algorithm X) for Exact Cover](https://arxiv.org/abs/cs/0011047)
- [S. W. Golomb, Polyominoes: Puzzles, Patterns, Problems, and Packings](https://press.princeton.edu/books/paperback/9780691024448/polyominoes)
