# Bimaru 4×4 战舰单人逻辑谜题与不相邻舰队唯一解实验室

- **批次编号**：`20270102-gem-102z8`（`P04` / `gem102z8`）
- **项目目录**：`bimaru-4x4-battleship-solitaire-puzzle-lab--gem102z8--p04`
- **分类**：`B` — 极简解谜与逻辑谜题
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

4×4 战舰单人谜题（Bimaru / Battleship Solitaire）交互实验室，严格执行行列舰格计数、舰队规格（1×3、1×2、2×1 或定制舰队）及八邻域互不接触约束，2 道内置关卡经 2¹⁶ 全状态穷举验证均为唯一解（SOLUTIONS=1）。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：独立评审（Reviewer-A）确认全状态穷举证明与前端舰型提示渲染为 PASS；V3 复验 verify_bimaru.py 保持 BM-1/BM-2 均 SOLUTIONS=1。

## 运行与复验方式

```bash
python3 verify_bimaru.py
```

## 权威参照（References）

- [Nikoli / World Puzzle Championship — Battleship Solitaire (Bimaru) Rules](https://en.wikipedia.org/wiki/Battleship_(puzzle))
- [Conceptis Puzzles — Battleships Rules & Solving Techniques](https://www.conceptispuzzles.com/index.aspx?uri=puzzle/battleships/rules)
- [Sevenster, M. (2004): Battleships as Decision Problem (ICGA Journal)](https://doi.org/10.3233/ICG-2004-27303)
