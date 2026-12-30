# Nanro 4×4 连通区域计数逻辑谜题实验室

- **项目编号**：`nanro-connected-region-4x4-puzzle-lab--gem42m9--p04`（批次 `20261231-gem-42m9` / 槽位 `P04`）
- **分类**：`B` — 可验证逻辑谜题与约束求解工作室
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否

## 项目简介

4×4 Nanro 逻辑谜题交互工具，校验单连通数字网络、无 2×2 满数字块、跨区相邻不同数与区域计数规则，2^16 穷举验证 NR-1/NR-2 均为唯一解。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 1 名独立只读子智能体评审。
- **V3**：根据 Reviewer #1 意见在 check() 中补齐每区域至少 1 个填数格的显式校验及 nums.length===0 边界保护。

## 权威参考资料

- [Nikoli / Janko — Nanro Puzzle Rules](https://www.janko.at/Raetsel/Nanro/index.htm)
- [GMPuzzles — Nanro Rules & Examples](https://www.gmpuzzles.com/blog/nanro-rules-and-info/)
- [Puzzle Team — Nanro Overview](https://puzz.link/rules.html?nanro)
