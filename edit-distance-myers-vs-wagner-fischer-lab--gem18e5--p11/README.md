# 探索研发：编辑距离 Myers O(ND) vs Wagner-Fischer vs Banded Ukkonen vs Hirschberg 基准实验室

- **项目 ID**：`edit-distance-myers-vs-wagner-fischer-lab--gem18e5--p11`
- **所属批次**：`20261230-gem-18e5`（槽位 `P11`）
- **类别**：`E` — 探索性算法与基准研究
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`3`
- **探索研发官方结论**：**`部分成立`**

## 项目简介

12 种子可复现实验对比 Wagner-Fischer、Banded Ukkonen、Myers O(ND) 与 Hirschberg 分治在近同源（N=600, 2% 编辑）与高分歧（N=300, 80% 编辑）序列上的操作步数与运行时间。

## 使用与验证

运行 `python3 edit_dist_lab.py --self-test` 验证 4 种算法距离完全一致，运行 `python3 edit_dist_lab.py` 复现 12 种子实验并生成 `results.json` 与 `benchmark_plot.png`。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审一致建议官方结论定为「部分成立」：H1 近同源场景 Myers 步数仅占 WF 的 0.22%（≤10% 通过）、Banded Ukkonen 9.4%（≤10% 通过）、Myers 加速 452.63×（≥5.0× 通过）；但 H2 高分歧场景因随机替/插/删抵消使实际平均编辑距离仅为 130.5（占 N 的 43.5%），Myers 步数占比 26.08%（未达 ≥35%）且加速 1.64×（未达 <1.5×），H2 诚实否证。同时指出 a==b 边界分支步数计数一致性小问题。
- **V3**：保持预注册 H1/H2 阈值与 12 种子实测数据零篡改，官方结论定为「部分成立」；修复 a==b 边界计数一致性并通过 --self-test 与图表视觉核验。

## 权威参照（≥3）

- [E. W. Myers (1986) — An O(ND) Difference Algorithm and Its Variations (Algorithmica)](https://link.springer.com/article/10.1007/BF01840446)
- [Wagner & Fischer (1974) — The String-to-String Correction Problem (JACM)](https://dl.acm.org/doi/10.1145/321796.321811)
- [D. S. Hirschberg (1975) — A Linear Space Algorithm for Computing Maximal Common Subsequences (CACM)](https://dl.acm.org/doi/10.1145/360825.360861)
