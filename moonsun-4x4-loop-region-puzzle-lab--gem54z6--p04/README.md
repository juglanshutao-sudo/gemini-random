# Moon-or-Sun 4×4 日月单圈区域谜题实验室

- **项目编号**：`moonsun-4x4-loop-region-puzzle-lab--gem54z6--p04`
- **所属批次**：`20261231-gem-54z6`（槽位 `P04`）
- **分类**：B · 严格唯一解组合逻辑谜题交互实验室
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`index.html`

## 项目简介

Nikoli Moon-or-Sun 4×4 单圈逻辑谜题实验室，配套 213 条 4×4 网格简单闭环全枚举验证器 verify_moonsun.py，MS-1 与 MS-2 两关均严格满足单次入区与日月交替全访唯一解。

## 验证与复测结果

- verify_moonsun.py 枚举全部 213 条 4×4 简单环：MS-1 SOLUTIONS=1 (emask=11144240)；MS-2 SOLUTIONS=1 (emask=10067463)。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：独立评审员 A 独立复验全部 213 条 4×4 简单环 PASS（MS-1 emask=11144240 与 MS-2 emask=10067463 均严格 SOLUTIONS=1，前端与验证器一致）。

## 权威参照

- [Nikoli Official — Moon-or-Sun Rules](https://www.nikoli.co.jp/en/puzzles/moon_or_sun/)
- [Puzz.link — Moon-or-Sun Rule Reference](https://puzz.link/rules.html?moonsun)
- [Graph Cycle Enumeration on Grid Graphs — Knuth TAOCP Vol. 4A](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
