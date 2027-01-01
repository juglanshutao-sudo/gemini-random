# 蜿蜒区块数阵 (Meandering Numbers 4×4) 宫内连续蛇形逻辑谜题实验室

- **项目编号**：`meandering-4x4-block-number-puzzle-lab--gem89l4--p04`（Batch `20270101-gem-89l4` / 槽位 `P04`）
- **类别**：B — 确定性唯一解逻辑谜题实验室
- **当前阶段**：`V3`（已完成，独立评审：1 名）
- **入口文件**：`index.html`

## 概述
4×4 Meandering Numbers 宫内 1..k 正交连续蛇形填数且八邻域无同数逻辑谜题交互实验室，内置两道经精确回溯器验证的唯一解关卡（MN-1、MN-2 均为 SOLUTIONS=1）。V3 将验证器尺寸从硬编码 4 参数化为 n = len(regions) 以支持任意 N×N 扩展。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见，将 verify_meandering.py 中的网格维度参数化为 n = len(regions)，消除硬编码限制并复验 MN-1/MN-2 唯一解全通过。

## 参考资料
- [Nikoli / Logic Masters Deutschland — Meandering Numbers Rules](https://logic-masters.de/Raetselportal/Suche/erweitert.php)
- [puzz.link — Number Path & Region Constraints Reference](https://puzz.link/rules.html)
- [Russell, S. & Norvig, P. (2020) — Artificial Intelligence: A Modern Approach (4th Ed., CSP Backtracking)](https://aima.cs.berkeley.edu/)
