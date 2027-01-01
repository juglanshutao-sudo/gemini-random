# 萤光折线 (Hotaru Beam 4×4) 射线折弯次数逻辑谜题实验室

- **项目编号**：`hotaru-beam-4x4-ray-turn-puzzle-lab--gem91n6--p04`（批次 `20270101-gem-91n6` · 槽位 `P04`）
- **分类**：`B` — 交互式逻辑谜题与求解器实验室
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

基于 Nikoli Hotaru Beam 规则的 4×4 交互式射线折弯谜题实验室，支持沿箭头方向逐格连线、90° 折弯计数与互不交叉校验；Python 精确回溯求解器 verify_hotaru.py 证实 HB-1（覆盖 14/16 格）与 HB-2（覆盖 12/16 格）均具有唯一解。

## 快速运行

- 入口文件：`index.html`
- 运行方式：在浏览器打开 `index.html`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：根据独立评审（NEEDS_FIX）修正 index.html 中 HB-1 按钮文案的“16格全覆盖”失实表述，更正为“关卡 HB-1 (唯一解 · 14/16格)”以与求解器实测一致。

## 权威参照（References）

- [Nikoli — Hotaru Beam Official Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/hotaru_beam/)
- [Puzz.link — Hotaru Beam Online Editor & Rules](https://puzz.link/rules.html?hotaru)
- [Conceptis / Puzzle Wiki — Hotaru Beam Variants](https://www.janko.at/Raetsel/Hotaru-Beam/index.htm)
