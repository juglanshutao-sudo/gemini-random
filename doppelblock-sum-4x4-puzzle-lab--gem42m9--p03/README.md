# Doppelblock 4×4 夹心求和逻辑谜题实验室

- **项目编号**：`doppelblock-sum-4x4-puzzle-lab--gem42m9--p03`（批次 `20261231-gem-42m9` / 槽位 `P03`）
- **分类**：`B` — 可验证逻辑谜题与约束求解工作室
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否

## 项目简介

4×4 Doppelblock（每行每列 2 黑格 + 1..2 数字，黑格间数字和等于线索）交互解题器，配套 Python 穷举验证脚本确认 DB-1/DB-2 均为唯一解（SOLUTIONS=1）。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 1 名独立只读子智能体评审。
- **V3**：Reviewer #1 独立复跑 verify_doppelblock.py 确认 DB-1 与 DB-2 均严格唯一解（PASS）。

## 权威参考资料

- [Nikoli / Logic Masters Deutschland — Doppelblock Rules](https://logic-masters.de/Raetselportal/Hilfe/regeln.php?id=55)
- [GMPuzzles — Doppelblock Instructions](https://www.gmpuzzles.com/blog/doppelblock-rules-and-info/)
- [Puzzle Wiki — Doppelblock](https://www.janko.at/Raetsel/Doppelblock/index.htm)
