# Tapa 连续黑墙环视线索逻辑谜题与唯一解验证实验室

- **项目 ID**：`tapa-clue-wall-puzzle-lab--gem29d6--p04`
- **所属批次**：`20261230-gem-29d6`（槽位 `P04`）
- **类别**：`B` — 经典组合逻辑谜题与唯一解验证实验室
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式 Tapa 4×4 逻辑谜题，完整实现 8 邻域环形连续黑段计数、单一四连通黑墙与禁止 2×2 黑块规则，并附 verify_tapa.py 对全部 2¹⁶ 状态穷举证明 2 道内置题均为唯一解（SOLUTIONS=1）。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #1 PASS：verify_tapa.py 穷举 65,536 状态证明两道题严格 SOLUTIONS=1，环视连续段与连通性校验与前端完全一致。

## 快速运行与复现

```bash
python3 verify_tapa.py
```

## 权威参照（≥ 3 个）

- [Tapa (puzzle) — Turkish Puzzle Championship / Puzzle Wiki](https://www.janko.at/Raetsel/Tapa/index.htm)
- [Moore neighborhood — Wikipedia](https://en.wikipedia.org/wiki/Moore_neighborhood)
- [Connected component (graph theory) — Wikipedia](https://en.wikipedia.org/wiki/Component_(graph_theory))
