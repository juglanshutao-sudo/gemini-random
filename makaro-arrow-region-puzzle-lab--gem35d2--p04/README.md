# Makaro 箭头区域极大值逻辑谜题与唯一解验证实验室

- **项目编号**：`makaro-arrow-region-puzzle-lab--gem35d2--p04`
- **批次与槽位**：`20261231-gem-35d2` / `P04`（类别 B：约束逻辑谜题与唯一解验证实验室）
- **入口文件**：`index.html`
- **独立评审份数**：1
## 摘要

实现 Nikoli 经典 Makaro 谜题（区域 1..k 不重、正交相邻不等、黑格箭头指向唯一严格最大邻格），附回溯唯一解验证器（双 4x4 关卡均 SOLUTIONS=1 VERIFIED）。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #1 独立运行 verify_makaro.py 确认双关卡唯一解且 HTML/Python 约束一致，判定 PASS。
- **V3**：完成 Node vm.Script 与 Python 验证器复验并整理交付文档。

## 权威参照

- [Nikoli — Makaro Official Rules](https://www.nikoli.co.jp/en/puzzles/makaro/)
- [Puzz.link — Makaro Rule Specification](https://puzz.link/rules.html?makaro)
- [Iwamoto, C. et al. — Makaro is NP-Complete (IEICE Trans.)](https://doi.org/10.1587/transinf.2017FCP0014)
