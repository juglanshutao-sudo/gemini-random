# Dudkowski (2016) 无平衡点隐藏混沌吸引子交互相图与李雅普诺夫实验室

- **项目编号**：`dudkowski-2016-hidden-chaos-lab--gem112j9--p09`
- **所属批次**：`20270102-gem-112j9`（槽位 `P09`）
- **分类**：`A` — 数学曲线与解析几何交互可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`1`

## 项目简介

纯前端 RK4 动力学交互实验室，复现 Wei (2011) / Dudkowski et al. (Physics Reports 2016) 经典零平衡点隐藏混沌系统（dx=-y, dy=x+z, dz=a·y²+x·z−b, b>0 无实平衡点），同步绘制 X–Z 与 X–Y 双相图投影并实时计算最大李雅普诺夫指数 λ₁（a=2.0, b=0.35 处 λ₁=+0.09030）。

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：1 名独立评审（A）给出 PASS_WITH_FIXES：Python 验证器三组预设 λ₁ 均准确无误；指出前端 simulate() 在 b>0.42 逃逸区域缺少 NaN/发散保护，且步数（3000/10000）与验证器（5000/20000）存在差异。
- **V3**：将前端模拟对齐为 warmup=5000, steps=20000，增加 NaN/r>1e4 逃逸检测（显示 Escaped / Diverged），并将 b 滑块上限收敛至安全吸引域 0.42；Node VM 复验 (2.0, 0.35) 得 λ₁=+0.09030 与 Python 完全一致。

## 权威参照（≥3）

- [Dudkowski, D. et al. (2016) — Hidden Attractors in Dynamical Systems (Physics Reports 637)](https://doi.org/10.1016/j.physrep.2016.05.002)
- [Wei, Z. (2011) — Dynamical behaviors of a chaotic system with no equilibria (Physics Letters A)](https://doi.org/10.1016/j.physleta.2011.10.040)
- [Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaos/)
