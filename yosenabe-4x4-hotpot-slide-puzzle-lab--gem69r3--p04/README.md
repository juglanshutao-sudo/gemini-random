# P04 · Yosenabe 4×4 寄锅滑行求和谜题与路径冲突检测实验室

- **项目 ID**：`yosenabe-4x4-hotpot-slide-puzzle-lab--gem69r3--p04`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：B · 逻辑谜题、约束满足与唯一解交互实验室
- **入口文件**：`index.html`
- **独立评审人数**：1

## 简介

纯前端 4×4 Yosenabe（寄锅）滑行逻辑谜题交互实验室，支持正交直线滑入锅格、路径冲突检测、锅内数字求和实时校核与 YN-1/YN-2 唯一解预设演示。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS WITH NOTES：整体交互与唯一解正确，但指出 validateState() 仅检查已移动食材间的路径碰撞，未阻止已移动食材穿过尚未移动食材的起始格。
- **V3**：在 validateState() 中预先收集所有未移动食材的起始格集合 unmoved，路径扫描时同步检查 used.has(k) || unmoved.has(k)，并通过 Node VM 构造穿越未移动格用例复验通过。

## 参考资料

- [Nikoli — Yosenabe Puzzle Rules & Design](https://www.nikoli.co.jp/en/puzzles/yosenabe/)
- [Janko.at — Yosenabe Logic Puzzle Collection](https://www.janko.at/Raetsel/Yosenabe/index.htm)
- [Iwamoto, C. & Haruishi, T. (2018) — Computational Complexity of Yosenabe Puzzles](https://doi.org/10.1587/transinf.2017FCP0010)
