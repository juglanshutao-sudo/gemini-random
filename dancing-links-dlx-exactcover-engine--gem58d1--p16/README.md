# 纯 Python 零依赖 Donald Knuth Dancing Links (DLX / Algorithm X) 精确覆盖引擎

- **项目 ID**：`dancing-links-dlx-exactcover-engine--gem58d1--p16`
- **所属批次**：`20261231-gem-58d1`（槽位 `P16`）
- **分类**：E · 零依赖经典算法与数据结构核心引擎
- **入口文件**：`dlx_engine.py`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

纯 Python 零依赖双向十字循环链表 Dancing Links (Algorithm X) 精确覆盖求解引擎，采用 MRV 最小分支列启发式，支持主列与次列（at-most-once）约束、早停 `limit` 剪枝，并内置 N 皇后（N=1..10 全匹配 OEIS A000170）与 9×9 数独唯一解求解器。

## 实测与验收结果

- `python3 dlx_engine.py --self-test` 输出 `nqueens_1_to_10_ms=67.43, sudoku_unique_ms=1.20`，N=1..10 皇后解数与 OEIS A000170 完全一致。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 审核 PASS：独立核验 N=1..10 皇后解数与 OEIS A000170 完全吻合（68.29ms）及数独唯一解（1.29ms）；建议在 `while r is not c:` 循环内补加 `limit` 早停判断。
- **V3**：采纳评审员 B 建议：在 `while r is not c:` 循环顶部新增 `if limit is not None and len(results) >= limit: break` 早停剪枝；复跑 `--self-test` PASS（`nqueens_1_to_10_ms=67.43, sudoku_unique_ms=1.20`）。

## 权威参照（≥ 3 项）

- [Knuth, D. E. (2000) — Dancing Links, Millennial Perspectives in Computer Science (arXiv:cs/0011047)](https://arxiv.org/abs/cs/0011047)
- [OEIS A000170 — Number of ways of placing n nonattacking queens on an n×n board](https://oeis.org/A000170)
- [Wikipedia — Knuth's Algorithm X & Exact Cover](https://en.wikipedia.org/wiki/Knuth%27s_Algorithm_X)
