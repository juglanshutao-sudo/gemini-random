# Stostone 4x4 重力落石区域谜题实验室

- **批次 / 槽位**：`20261231-gem-39h6` / `P04`
- **类别**：B（穷举验证唯一解离线逻辑谜题）
- **入口文件**：`index.html`
- **独立评审**：1 人次（已完成 V0—V3 闭环）

## 项目摘要

离线 4×4 Stostone 重力落石区域谜题实验室，含 2 道经 2^16 全空间穷举确认唯一解的关卡，严格校验区域石块数、区域内四连通、跨区不相邻以及重力下落后恰好填满下半盘约束。

## V3 评审修复与复验

V2 独立评审 PASS：verify_stostone.py 2^16 穷举唯一解通过，重力每列 2 石约束与区域 BFS 连通性校验严谨无空数组风险。

## 权威参照

- [Nikoli — Stostone Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/stostone/)
- [Grandmaster Puzzles — Stostone Rules & Examples](https://www.gmpuzzles.com/blog/stostone-rules-and-info/)
- [Puzz.link — Stostone Online Rules](https://puzz.link/rules.html?stostone)
