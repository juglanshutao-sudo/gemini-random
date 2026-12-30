# Numberlink 4x4 全盘路径连线谜题实验室

- **项目 ID**：`numberlink-path-connect-puzzle-lab--gem37f4--p03`
- **所属批次**：`20261231-gem-37f4`（槽位 `P03`，类别 `B` — 经典逻辑谜题与唯一解验证实验室）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`index.html`
- **独立评审**：1 名独立只读评审员

## 项目简介
内置 2 道经 Python 穷举验证具唯一满盘解的 4×4 Numberlink 谜题，前端校验全格覆盖、端点度为 1、中间点度为 2 及单连通性（排除孤立环）。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审 PASS：verify_numberlink.py 唯一解验证与前端题面/答案/连通性规则完全一致。

## 权威参照
- [Nikoli — Numberlink Rules](https://www.nikoli.co.jp/en/puzzles/numberlink/)
- [Wikipedia — Numberlink](https://en.wikipedia.org/wiki/Numberlink)
- [Adcock et al. (2015) — Zig-Zag Numberlink is NP-Complete](https://arxiv.org/abs/1410.5845)
