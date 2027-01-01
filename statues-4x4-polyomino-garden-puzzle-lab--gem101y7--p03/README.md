# Statues 4×4 雕像多联骨牌连通逻辑谜题实验室

- **项目 ID**：`statues-4x4-polyomino-garden-puzzle-lab--gem101y7--p03`
- **批次 / 槽位**：`20270102-gem-101y7` / `P03`
- **分类**：B · 逻辑谜题与组合验证
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 项目简介

Statues 4×4 多联骨牌连通谜题交互页面与 2^16 穷举唯一解验证脚本（ST-1 L3+O2+O1 与 ST-2 I3+O2+O1 均实测 SOLUTIONS=1）。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 1 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：采纳独立评审建议，将目标黑格数改为由骨牌库 p.bank 动态计算，并锁定 ●/○ 线索格防止误触切换；复验两关卡唯一解均为 1。

## 权威参照（≥3）

- [Grandmaster Puzzles: Statue Park Rules & Archive](https://www.gmpuzzles.com/blog/statue-park-rules-and-info/)
- [Nikoli Logic Puzzles Overview](https://www.nikoli.co.jp/en/puzzles/)
- [Golomb, S. W. (1994): Polyominoes: Puzzles, Patterns, Problems, and Packings](https://press.princeton.edu/books/paperback/9780691024448/polyominoes)
