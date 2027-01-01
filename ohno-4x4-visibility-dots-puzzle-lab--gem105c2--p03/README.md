# 0h n0 (Oh No) 4×4 四向可见蓝点逻辑谜题与唯一解验证实验室

- **项目编号**: `ohno-4x4-visibility-dots-puzzle-lab--gem105c2--p03`
- **批次**: `20270102-gem-105c2`（槽位 `P03`）
- **分类**: B · 交互逻辑谜题与唯一解验证
- **入口文件**: `index.html`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

交互式 4×4 0h n0 逻辑谜题实验室，支持内置多道经 2^16 穷举验证唯一解的关卡、实时可见计数校验与红/蓝状态切换；verify_ohno.py 独立验证 OHNO-1 与 OHNO-2 均严格存在唯一解。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 A（PASS）：verify_ohno.py 2^16 穷举确认 OHNO-1/OHNO-2 均严格唯一解，终局校验精确且 DOM 全程采用 textContent 安全渲染。
4. **V3**: 评审通过，复跑 verify_ohno.py 全部通过。

## 权威参照（≥ 3 项）

- [Q42 — 0h n0 Official Puzzle Rules](https://0hn0.com/)
- [Nikoli — Kuromasu (Where is Black Cells) Visibility Logic](https://www.nikoli.co.jp/en/puzzles/where_is_black_cells/)
- [Wikipedia — Kuromasu (NP-completeness & visibility constraints)](https://en.wikipedia.org/wiki/Kuromasu)
