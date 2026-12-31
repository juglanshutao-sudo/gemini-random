# Yajisan-Kazusan 4×4 谎言箭头涂黑谜题实验室

- **项目编号**：`yajikazu-4x4-arrow-shade-puzzle-lab--gem53y5--p03`（P03 / 批次 `20261231-gem-53y5`）
- **分类**：B · 精确唯一解组合逻辑谜题
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目摘要

Nikoli 经典 Yajisan-Kazusan 4×4 交互谜题与 2^16 穷举唯一解验证器（verify_yajikazu.py），关卡 YK-1 与 YK-2 均严格验证 SOLUTIONS=1 且各含 2 个涂黑谎言格。

## 迭代记录（V0—V3）

1. **V0**：完成历史 832 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值实验验证。
3. **V2**：组织 1 名独立只读评审员审查代码、边界条件与统计公平性。
4. **V3**：采纳独立评审员 A 意见：修复 index.html 中「显示唯一解」按钮引用 PUZZLES[cur].sol 未定义及格点索引格式转换缺陷，并同步更正 YK-2 按钮文案为「含 2 谎言格」，重跑 verify_yajikazu.py 复验通过。

## 权威参照（≥ 3 项）

- [Nikoli — Yajisan-Kazusan Official Rules](https://www.nikoli.co.jp/en/puzzles/yajisan_kazusan/)
- [Puzz.link — Yajisan-Kazusan Interactive Spec](https://puzz.link/rules.html?yajikazu)
- [Wikipedia — Nikoli Logic Puzzles](https://en.wikipedia.org/wiki/Nikoli)
