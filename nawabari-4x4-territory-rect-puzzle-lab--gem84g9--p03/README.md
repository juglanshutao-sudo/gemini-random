# 4×4 领地矩形分割谜题实验室 (Nawabari)

- **项目编号**：`nawabari-4x4-territory-rect-puzzle-lab--gem84g9--p03`
- **所属批次**：`20270101-gem-84g9`（槽位 `P03`，类别 `B`）
- **探索研发**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`index.html / verify_nawabari.py`

## 简介

基于 Nikoli Nawabari（なわばり）规则的 4×4 矩形领地分割交互谜题与精确求解验证器：`verify_nawabari.py` 穷举全部 70,878 种合法矩形剖分并严格证明内置谜题 NW-1 与 NW-2 均为唯一解（SOLUTIONS=1），前端支持边线切换、数字边界约束实时校验与一键提示。

## 运行与验证

浏览器打开 `index.html` 游玩，或运行 `python3 verify_nawabari.py` 复现唯一解证明。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-A 运行 `verify_nawabari.py` 复核 70,878 种剖分与 NW-1/NW-2 唯一解（SOLUTIONS=1），判定 PASS。

## 参考资料

- [Nikoli — Nawabari Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/nawabari/)
- [Puzzle-Loop / Penpa+ Nawabari Specification](https://swaroopg92.github.io/penpa-edit/)
- [GMPuzzles — Nawabari Examples & Solving Techniques](https://www.gmpuzzles.com/blog/tag/nawabari/)
