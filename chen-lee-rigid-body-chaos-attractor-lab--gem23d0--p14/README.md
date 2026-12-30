# Chen-Lee 刚体反馈混沌吸引子 3D 实验室 (`P14`)

- **批次**：`20261230-gem-23d0` · **类别**：`F` (非线性动力学与混沌模拟) · **入口**：`index.html`
- **独立评审数**：1 · **状态**：已完成 (`V3`)

## 简介

Chen & Lee (2004) 欧拉刚体陀螺反馈混沌系统（dx=ax-yz, dy=by+xz, dz=cz+xy/3）3D 相空间实验室，RK4 积分与微扰双轨发散对比，提供经 88 点二维网格验证的有界滑块 a∈[4,6], c∈[-0.45,-0.32]。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：独立评审 #3 在 a∈[4,6] × c∈[-0.45,-0.32] 全部 88 个二维网格点执行 30,000 步 RK4 扫描，0 发散，经典 (5,-10,-0.38) 下 max_radius=22.0565、chaos_max_div=28.6106，散度 a+b+c<0 恒成立（PASS）。
- **V3 修复与复验**：保留 verify_chen_lee.py 验证器与 3D 相空间交互界面，完成元数据归档。

## 权威参照

- [H.-K. Chen & C.-I. Lee (2004) — Anti-control of chaos in rigid body motion (Chaos, Solitons & Fractals 21(3))](https://www.sciencedirect.com/science/article/pii/S096007790300580X)
- [J. C. Sprott — Chaos and Time-Series Analysis](https://sprott.physics.wisc.edu/chaos/)
- [Wikipedia — Multiscroll & Rigid-Body Chaotic Attractors](https://en.wikipedia.org/wiki/Attractor)
