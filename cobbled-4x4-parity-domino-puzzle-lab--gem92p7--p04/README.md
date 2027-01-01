# Cobbled 4×4 奇偶多米诺覆铺逻辑谜题与唯一解求解实验室

- **项目编号**：`cobbled-4x4-parity-domino-puzzle-lab--gem92p7--p04`
- **批次号**：`20270101-gem-92p7`（槽位 `P04`）
- **分类**：B — 逻辑谜题与组合求解器
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目概述与实测结果

实现 4×4 奇偶约束多米诺覆铺（Cobbled）交互谜题与精确求解脚本 verify_cobbled.py，实时检测多米诺配对、奇偶区域合法性并严格证明 CB-1 与 CB-2 均具备唯一解。

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 1 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：独立子智能体评审一次性 PASS；verify_cobbled.py 复核 CB-1/CB-2 唯一解无误，棋盘点击交互与冲突高亮正常。

## 真实权威参照

- [Puzz.link — Domino & Parity Region Logic Puzzles](https://puzz.link/list.html)
- [R. Kenyon, An Introduction to the Dimer Model (ICTP Lectures)](https://arxiv.org/abs/math/0310326)
- [W. Thurston, Conway's Tiling Groups (Amer. Math. Monthly, 1990)](https://www.jstor.org/stable/2324578)
