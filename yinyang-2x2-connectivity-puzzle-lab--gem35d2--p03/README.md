# 阴阳连通（Yin-Yang / Shiromaru-Kuromaru）4x4 唯一解谜题实验室

- **项目编号**：`yinyang-2x2-connectivity-puzzle-lab--gem35d2--p03`
- **批次与槽位**：`20261231-gem-35d2` / `P03`（类别 B：约束逻辑谜题与唯一解验证实验室）
- **入口文件**：`index.html`
- **独立评审份数**：1
## 摘要

实现双色四连通且无 2x2 同色块的 Yin-Yang 交互式谜题，并附带穷举 2^16 状态的 Python 唯一解验证器（双 4x4 关卡均 SOLUTIONS=1 VERIFIED）。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #1 独立运行 verify_yinyang.py 确认双关卡唯一解（5 提示 / 4 提示）且前后端连通性与 2x2 规则完全一致，判定 PASS。
- **V3**：完成 Node vm.Script 与 Python 验证器全量复验。

## 权威参照

- [Nikoli — Shiromaru-Kuromaru (Yin-Yang) Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/)
- [Puzz.link — Yin-Yang Rule Specification](https://puzz.link/rules.html?yinyang)
- [Demaine, E. et al. — Yin-Yang is NP-complete (CCCG)](https://arxiv.org/abs/2105.05937)
