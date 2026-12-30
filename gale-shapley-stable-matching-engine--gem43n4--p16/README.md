# Gale-Shapley 延迟接受稳定匹配引擎与阻塞对验证器

- **项目编号**：`gale-shapley-stable-matching-engine--gem43n4--p16`（Batch `20261231-gem-43n4` / `P16`）
- **分类**：E — 经典算法与离散优化交互引擎
- **入口文件**：`gale_shapley.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

实现经典 Gale-Shapley 延迟接受算法（提议方最优与接收方最优双向求解）、O(n²) 阻塞对完备验证器及大规模随机偏好压力测试（n=0/1 边界 + 100/100 随机实例无阻塞对 + n=300 耗时 ~3.0ms）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 建议在 find_blocking_pairs 中增加越界下标与非法匹配边界检查，--self-test 全部通过。

## 权威参考（≥3）

- [D. Gale & L. S. Shapley, College Admissions and the Stability of Marriage (Amer. Math. Monthly, 1962)](https://www.jstor.org/stable/2312726)
- [D. Gusfield & R. W. Irving, The Stable Marriage Problem: Structure and Algorithms (MIT Press, 1989)](https://mitpress.mit.edu/9780262071185/the-stable-marriage-problem/)
- [Nobel Prize 2012 Economic Sciences Background: Stable Allocations](https://www.nobelprize.org/prizes/economic-sciences/2012/summary/)
