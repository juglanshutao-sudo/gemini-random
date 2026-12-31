# P03 · Minarism 4×4 不等号与差值约束谜题实验室（唯一解验证）

- **项目 ID**：`minarism-4x4-inequality-diff-puzzle-lab--gem74w8--p03`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：B · 组合逻辑谜题与唯一解求解器实验室
- **状态**：已完成（V3）
- **独立评审人数**：1 名
- **入口文件**：`index.html`
## 项目简介

支持相邻格大小不等号（< / >）与精确绝对差值（|a−b|=d）双约束的 4×4 拉丁方 Minarism 交互谜题实验室，配套 verify_minarism.py 穷举 576 个 4×4 拉丁方，数学证明内置关卡 MN-1、MN-2 均为严格唯一解。

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：独立评审员 A 评 PASS（通过）：复运行 verify_minarism.py 确认 MN-1 与 MN-2 在全部 576 个 4×4 拉丁方中均严格唯一（solutions=1），前端交互冲突高亮准确。
4. **V3（修复与复验）**：保留 V1 经数学验证的核心谜题与校验器，补全元数据与 README 文档。

## 运行方式

在浏览器打开 `index.html` 交互求解；运行 `python3 verify_minarism.py` 复现全部 576 个拉丁方唯一解证明。

## 权威参考资料

- [Nikoli — Minarism Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/)
- [Wikipedia — Futoshiki (Inequality Latin Square Puzzles)](https://en.wikipedia.org/wiki/Futoshiki)
- [OEIS A002860 — Number of Latin squares of order n (n=4 -> 576)](https://oeis.org/A002860)
