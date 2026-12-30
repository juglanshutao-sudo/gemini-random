# Nosé-Hoover 恒温振子混沌海与 KAM 环面三维 RK4 实验室

- **项目编号**：`nose-hoover-thermostat-chaos-lab--gem20a7--p14`（Batch `20261230-gem-20a7` / `P14`）
- **类别**：`F` — 数值物理与动力系统
- **入口文件**：`index.html`
- **当前状态**：`已完成`（`V3`）

## 简介

交互式 Nosé-Hoover 恒温振子（dx=y, dy=-x+yz, dz=a-y^2）三维 RK4 相空间实验室，默认启动于经典 Sprott 混沌海初值 (0, 5, 0) 并支持探索恒温参数 a 与初值 x0 下的混沌海/正则 KAM 环面共存现象。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #3 发现 2 个 MAJOR 问题：index.html 滑块 value='0.0' 低于 min='0.2' 被浏览器静默钳位，且前端初值 [x0, 0.5, 0] 落入正则 KAM 环面（max_div=0.0242）与验证脚本混沌海初值 (0, 5, 0) 不一致。
- **V3**：对齐前端滑块 min='0.0'、value='0.0' 与初始条件 [x0, 5.0, 0.0]（经典 Sprott 混沌海），同步清理验证脚本注释并复验 verify_nose_hoover.py（max_radius=4.999, chaos_max_div=7.4238, slider_range_bounded=true）与 Node 语法全量 PASS。

## 参考资料

- [William G. Hoover (1985) — Canonical dynamics: Equilibrium phase-space distributions (Phys. Rev. A 31, 1695)](https://journals.aps.org/pra/abstract/10.1103/PhysRevA.31.1695)
- [Posch, Hoover & Vesely (1986) — Canonical dynamics of the Nosé oscillator (Phys. Rev. A 33, 4253)](https://journals.aps.org/pra/abstract/10.1103/PhysRevA.33.4253)
- [J. C. Sprott (1994) — Case A (Nosé-Hoover) Chaotic Flow](https://sprott.physics.wisc.edu/chaos/sprott94.htm)
