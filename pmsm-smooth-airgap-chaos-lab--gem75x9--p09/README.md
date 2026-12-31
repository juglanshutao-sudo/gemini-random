# PMSM 均匀气隙永磁同步电机混沌动力学实验室

- **项目编号**：`pmsm-smooth-airgap-chaos-lab--gem75x9--p09`（Batch `20270101-gem-75x9` / `P09`）
- **类别**：A · 交互几何、混沌动力学与可视化实验室
- **入口文件**：`index.html`
- **独立评审**：1 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

基于 Li et al. (2002) 无量纲均匀气隙 PMSM 三维自治系统的交互式混沌相图实验室（RK4 积分 + 3D 投影旋转），配套 Benettin 最大李雅普诺夫指数验证脚本（verify_pmsm.py），实测 γ=18/20/25 对应 λ₁=+0.45506/+0.47394/+0.54803。

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：核验 PMSM 方程组、RK4 步长稳定性及 Benettin 算法所得 3 组正李雅普诺夫指数均准确可复现。
- **V3**：保持完整实现与独立验证脚本一致，复核三组工况 λ₁>0 及相空间交互渲染无回归。

## 权威参考资料

- [Li, Z. et al. (2002) — Modeling, Analysis and Bifurcation of Permanent-Magnet Synchronous Motor, IEEE Trans. Circuits Syst. I](https://doi.org/10.1109/81.989176)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica](https://doi.org/10.1007/BF02128236)
- [Strogatz, S. H. — Nonlinear Dynamics and Chaos (2nd ed.)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
