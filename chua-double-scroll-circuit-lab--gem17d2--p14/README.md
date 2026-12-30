# Chua 双涡卷混沌电路 RK4 仿真与相图实验室

- **项目 ID**：`chua-double-scroll-circuit-lab--gem17d2--p14`
- **批次**：`20261230-gem-17d2`（槽位 `P14`）
- **类别**：`D` — 非线性动力学与科学可视化
- **入口文件**：`index.html`
- **独立评审数**：1 名
## 项目简介

交互式 Chua 非线性分段电阻电路 RK4 数值仿真（dt=0.005），支持调节 α/β 观察单涡卷周期态与经典双涡卷奇异吸引子，内置数值发散实时检测守卫与独立 Python 校验脚本。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #3（MAJOR）：实测发现在极端参数角落（α=16.5, β=14.0）下轨迹 2000 步内发散为 NaN，V1 前端无有限性守卫且静默误标为 'Single-Scroll / Periodic Regime'。
- **V3（修复复验）**：前端将步长加密至 dt=0.005 并增加 Number.isFinite && |x|<100 发散中断守卫与 'Diverged / Unstable Parameters' 状态提示；verify_chua.py 新增双涡卷校验（left=16162, right=13838, max_div=8.166）与 (16.5, 14.0) 发散守卫回归测试并通过。

## 真实权威参照

- [Matsumoto, Chua & Komuro (1985) — The Double Scroll (IEEE Trans. Circuits and Systems)](https://ieeexplore.ieee.org/document/1085791)
- [Leon O. Chua (1992) — The Genesis of Chua's Circuit (AEÜ)](https://people.eecs.berkeley.edu/~chua/papers/Chua92b.pdf)
- [Scholarpedia — Chua Circuit](http://www.scholarpedia.org/article/Chua_circuit)
