# Putteria 4×4 区域数字孤立约束逻辑谜题与唯一解求解实验室

- **项目编号**：`putteria-4x4-region-number-puzzle-lab--gem93q8--p03`（批次 `20270101-gem-93q8` / 槽位 `P03`）
- **类别**：`B` — 逻辑谜题与约束满足交互实验室
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

内置精确回溯求解器验证两道 4×4 Putteria 谜题（每区域恰好放置一个等于区域面积的数字，且数字格正交不相邻、同行/列无重复数字）：PT-1（唯一解 [1,3,6,8,11]）与 PT-2（唯一解 [0,3,6,9,14]），提供实时规则校验与交互式解题界面。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：Reviewer A 评审一次性 PASS，确认两道题均具备严格唯一解且前端校验逻辑与回溯求解器一致。

## 真实权威参照

- [Nikoli Puzzle Rules Archive: Putteria](https://www.nikoli.co.jp/en/puzzles/)
- [PZPR / Penpa+ Open-Source Logic Puzzle Specification](https://github.com/swaroopg92/penpa-edit)
- [CSP & Exact Cover Backtracking (Donald E. Knuth, TAOCP Vol. 4B)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
