# Barnes-Hut 四叉树星系 N 体引力交互沙盒

- **批次 / 槽位**: `20261230-g14t` / `P10`
- **类别 / 标签**: `A` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/Visual/AI/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

结合 Python 精确物理核与零依赖 HTML5 Canvas 实时交互沙盒的 Barnes-Hut $O(N \log N)$ 二维星系引力模拟器，支持双星系碰撞、旋转吸积盘与 Plummer 球状星团预设、四叉树网格可视化、张角 θ 实时调节与能量守恒监测。

## 核心机制

采用 Kick-Drift-Kick 辛蛙跳积分器保持长期轨道能量稳定；四叉树叶节点在达到最大深度时将重合粒子安全收纳至饱和列表（saturated leaf list）而非丢弃质量，并对零质量质心更新与能量计算做完整数值保护。

## V2–V3 实测结果与验收结论

全部 V2 物理核单测 PASS：验证 θ=0 退化至精确 $O(N^2)$ 引力误差 <1e-10、完全重合粒子总质量严格守恒、零质量粒子无 NaN，以及 50 步辛蛙跳积分下系统总机械能漂移 <1%；HTML 沙盒同步升级为 Kick-Drift-Kick 辛积分、暂停/继续开关与实时能量遥测（因沙盒容器 seccomp/zygote 限制无法启动无头 Chromium 截屏，如实标注）。

## V2 独立对抗评审整改摘要

- 修复四叉树在重合坐标达到最大深度时丢弃次粒子质量的缺陷，改为饱和叶节点多粒子列表累加计算。
- 增加零质量质心除零保护，并将前端 HTML 沙盒由半隐式欧拉升级为 Kick-Drift-Kick 辛蛙跳积分，新增暂停控制与实时能量/节点数遥测。

## 参考项目与文献

- https://www.scirp.org/reference/referencespapers?referenceid=2038031
- https://arborjs.org/docs/barnes-hut
- https://jheer.github.io/barnes-hut/
- https://www.cs.princeton.edu/courses/archive/fall03/cs126/assignments/barnes-hut.html
- https://people.eecs.berkeley.edu/~demmel/cs267/lecture26/lecture26.html
- https://github.com/arnavlul/BarnesHutSimulation/
