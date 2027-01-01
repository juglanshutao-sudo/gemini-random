# Hebichigo 4×4 无碰蛇形条带逻辑谜题实验室

- **项目编号**：`hebichigo-4x4-snake-strip-puzzle-lab--gem103a9--p04`
- **所属批次**：`20270102-gem-103a9`（槽位 `P04`）
- **分类**：B（益智逻辑谜题与算法验证）
- **入口文件**：`index.html`
- **迭代阶段**：V3（已完成）
- **独立评审数**：1

## 项目简介

4×4 网格双条正交互不相邻蛇形路径（允许对角顶点接触，长度 ≥ 3、无分叉、无环）逻辑谜题交互实验室，附带 verify_hebichigo.py 2¹⁶ 全状态穷举器，验证 HB-1 与 HB-2 均严格唯一解（SOLUTIONS=1）。

## V3 评审修复与复验

依据独立评审（Reviewer-A，MINOR）在页面规则说明中明确标注“正交互不相邻（允许对角顶点接触）”，与 verify_hebichigo.py 判定逻辑完全一致并通过 node --check 复验。

## 权威参照（≥3）

- [Nikoli — Hebi-Ichigo (Snake-Strawberry) Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/hebi-ichigo/)
- [puzz.link — Hebi-Ichigo Interactive Rules & Archive](https://puzz.link/rules.html?hebi)
- [Knuth, D. E. (2015): The Art of Computer Programming, Vol. 4B (Backtracking & Exact Cover)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
