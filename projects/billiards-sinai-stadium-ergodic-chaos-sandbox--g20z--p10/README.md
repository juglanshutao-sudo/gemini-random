# Bunimovich 体育场与圆形台球遍历混沌物理沙盒

- **槽位 / 批次**: `P10` / `20261230-g20z`
- **分类**: `A` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

结合精确解析射线-圆弧/直线反射引擎（Python）与交互式 Canvas 双轨分岔可视化（Web），定量演示可积圆形台球（L=0，角动量严格守恒）到 Bunimovich 体育场台球（L>0，指数级敏感依赖与遍历混沌）的动力学相变。

## 核心机制

采用尺度自适应数值容差与严格内部初始点/参数校验，实时对比 10⁻⁶ 初始角微扰在 35 次碰撞后的轨线发散距离，并通过圆形台球角动量 L=x·vy−y·vx 守恒与单位速度不变性自动化验证。

## V2–V3 实测结果与验收结论

V2 单元测试与 node --check 全通：验证体育场（L=1.0）微扰 35 碰后发散 >0.1 而圆形（L=0）<1e-3、全部 50 碰单位速度误差 <1e-12、圆形台球 40 碰角动量守恒精度 <1e-9，且非法越界初始点与负半长安全抛出 ValueError。

## V2 独立对抗评审整改摘要

- 增加 radius>0、half_len>=0、bounces>=0 与严格内部点校验，并将碰撞容差改为尺度自适应 eps。
- 补齐单位速度、圆形台球角动量守恒与非法参数拒绝的单元测试。

## 参考项目与文献

- https://projecteuclid.org/journals/communications-in-mathematical-physics/volume-65/issue-3/On-the-ergodic-properties-of-nowhere-dispersing-billiards/cmp/1103904878.full
- https://www.mathnet.ru/eng/rm5322
- http://www.scholarpedia.org/article/Dynamical_billiards
