# Mejilink 4×4 拼块周界单环逻辑谜题与唯一解验证实验室

- **项目 ID**：`mejilink-4x4-tile-loop-puzzle-lab--gem99w5--p04`
- **批次 / 槽位**：`20270102-gem-99w5` / `P04`
- **类别**：B（逻辑谜题与组合求解）
- **入口文件**：`index.html`
- **配额属性**：探索研发=否 · 真实需求证据=否 · 独立评审=1 人次
- **当前状态**：`已完成 (V3)`

## 简介

离线交互式 4×4 Mejilink 单闭环逻辑谜题工作室，配套 Python 213 条简单环穷举验证器确认两道内置题（周长 14 与 10）均严格满足唯一解（SOLUTIONS=1）。

## V3 评审修复与验证记录

独立评审 Reviewer-A 判定 PASS；`verify_mejilink.py` 复验全部 213 条 4×4 简单环，Puzzle 1（loop_len=14）与 Puzzle 2（loop_len=10）均为 `SOLUTIONS=1`。

## 真实权威参照

- [Nikoli: Mejilink Rules & Overview](https://www.nikoli.co.jp/en/puzzles/mejilink/)
- [Puzz.link: Mejilink Interactive Rules](https://puzz.link/rules.html?mejilink)
- [PZPR / Penpa+: Mejilink Constraint Specification](https://github.com/robx/pzprjs)
