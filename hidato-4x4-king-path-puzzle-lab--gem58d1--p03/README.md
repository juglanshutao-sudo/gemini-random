# Hidato 4×4 国王步连续数字路径逻辑谜题与唯一解实验室

- **项目 ID**：`hidato-4x4-king-path-puzzle-lab--gem58d1--p03`
- **所属批次**：`20261231-gem-58d1`（槽位 `P03`）
- **分类**：B · 逻辑谜题交互实验室与唯一解穷举验证器
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

纯前端 4×4 Hidato（国王步八邻域 1..16 哈密顿路径）交互式谜题实验室，附带 Python 穷举验证器 `verify_hidato.py`，内置两道经典题盘（HD-1 与 HD-2），均经全空间回溯穷举证实存在严格唯一解（SOLUTIONS=1）。

## 实测与验收结果

- `python3 verify_hidato.py` 实测 `HD-1: SOLUTIONS=1`、`HD-2: SOLUTIONS=1`。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS：运行 `verify_hidato.py` 独立证实 HD-1 与 HD-2 均为 SOLUTIONS=1，八邻域连通与终点校验逻辑正确。
- **V3**：完成回归复验与文档归档，HD-1/HD-2 唯一解校验全部通过。

## 权威参照（≥ 3 项）

- [Gyora M. Benedek — Official Hidato Logic Puzzle Rules](https://www.hidato.com/)
- [Wikipedia — Hidato (King-Move Number Path Puzzle)](https://en.wikipedia.org/wiki/Hidato)
- [Nikoli / Logic Puzzle Research — Hamiltonian Path Puzzles on Grids](https://en.wikipedia.org/wiki/Hamiltonian_path)
