# Sujiko 3×3 四圆交点求和数独逻辑谜题实验室

- **批次编号**：`20270102-gem-102z8`（`P03` / `gem102z8`）
- **项目目录**：`sujiko-3x3-circle-sum-puzzle-lab--gem102z8--p03`
- **分类**：`B` — 极简解谜与逻辑谜题
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

3×3 网格填入 1–9 不重复数字并满足 4 个内交点圆圈 2×2 四邻之和的逻辑谜题实验室，内含 2 道经 9! = 362,880 全排列穷举证明唯一解（SOLUTIONS=1）的关卡及实时四圆约束校验界面。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：独立评审（Reviewer-A）确认唯一解验证与交互逻辑均为 PASS，无缺陷；V3 复验 verify_sujiko.py 保持 SJ-1/SJ-2 均 SOLUTIONS=1。

## 运行与复验方式

```bash
python3 verify_sujiko.py
```

## 权威参照（References）

- [Kobayashi, J. — Sujiko Puzzle Official Rules (Jai Kobayaashi)](https://en.wikipedia.org/wiki/Sujiko)
- [The Telegraph Puzzles — Sujiko Number Puzzle Guide](https://puzzles.telegraph.co.uk/)
- [Knuth, D. E. (2011): The Art of Computer Programming, Vol. 4A — Permutations](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
