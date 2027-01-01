# 4×4 对角斜线无环谜题实验室 (Slalom / Gokigen Naname)

- **项目编号**：`slalom-4x4-diagonal-gate-puzzle-lab--gem84g9--p04`
- **所属批次**：`20270101-gem-84g9`（槽位 `P04`，类别 `B`）
- **探索研发**：否 | **真实需求证据**：否 | **独立评审数**：1
- **入口文件**：`index.html / verify_slalom.py`

## 简介

基于 Nikoli Gokigen Naname（Slalom）规则的 4×4 对角斜线无环逻辑谜题与穷举验证器：`verify_slalom.py` 遍历全部 65,536 种斜线配置筛出 32,625 种无环图，并严格验证内置谜题 SL-1（mask=43182）与 SL-2（mask=6176）均为唯一解（SOLUTIONS=1），支持交互绘线、顶点度数校验与闭环高亮检测。

## 运行与验证

浏览器打开 `index.html` 游玩，或运行 `python3 verify_slalom.py` 复现唯一解验证。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-A 运行 `verify_slalom.py` 复核 32,625/65,536 无环配置及 SL-1/SL-2 唯一解（SOLUTIONS=1），判定 PASS。

## 参考资料

- [Nikoli — Gokigen Naname (Slalom) Rules](https://www.nikoli.co.jp/en/puzzles/gokigen_naname/)
- [Simon Tatham's Portable Puzzle Collection — Slant](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/slant.html)
- [Wikipedia — Gokigen Naname](https://en.wikipedia.org/wiki/Gokigen_Naname)
