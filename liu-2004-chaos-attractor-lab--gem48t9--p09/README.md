# Liu（2004）双涡卷三维混沌吸引子动力学实验室

- **项目编号**：`liu-2004-chaos-attractor-lab--gem48t9--p09`（Batch 48 / `20261231-gem-48t9` / `P09`）
- **类别**：A. 数学几何与混沌动力学可视化
- **入口文件**：`index.html`
- **探索研发**：否 | **真实需求证据**：否 | **独立评审数**：1

## 项目简介

Liu（2004）三维二次非线性双涡卷混沌吸引子交互实验室（dx=10(y-x), dy=bx-xz, dz=-2.5z+4x²），配 RK4 实时轨道投影、散度 -12.5 展示与 Python 正 Lyapunov 指数验证。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 1 名独立只读评审员审计。
- **V3**：采纳独立评审 #1 建议，将画布缩放由 5.4 下调至 4.2 消除 z∈[13.9,93.9] 顶部裁剪，verify_liu_2004.py 验证 b=40 时 λ₁=1.4876。

## 真实权威参照

- [C. Liu et al., A new chaotic attractor (Chaos, Solitons & Fractals, 2004)](https://www.sciencedirect.com/science/article/pii/S0960077904002371)
- [Sprott, Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaos/)
- [Scholarpedia: Chaotic Attractors](http://www.scholarpedia.org/article/Attractor)
