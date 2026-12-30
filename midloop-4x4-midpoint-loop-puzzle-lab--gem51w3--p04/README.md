# Mid-Loop 4×4 中点回路逻辑谜题实验室

- **批次 / 槽位**：`20261231-gem-51w3` / `P04`
- **类别**：B · 逻辑谜题与约束求解实验室
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`index.html`

## 简介
Nikoli Mid-Loop 4×4 交互回路棋盘与 Python 全简单环穷举验证器，校验单一不自交闭合回路穿过全部圆点且每个圆点恰位于所在直线段正中点；双关卡 ML-1/ML-2 证实唯一解。

## V3 独立评审修复与复验
将 verify_midloop.py 回路最小长度门槛由 ln>=6 放宽至 ln>=4（覆盖 1×1 方环，共 213 条简单环）并复验双关卡仍为唯一解。

## 权威参照
- [Nikoli — Mid-Loop Official Rules](https://www.nikoli.co.jp/en/puzzles/mid-loop/)
- [Grandmaster Puzzles — Mid-Loop Rules](https://www.gmpuzzles.com/blog/mid-loop-rules-and-info/)
- [Puzz.link — Mid-Loop Interactive Player](https://puzz.link/p?midloop)
