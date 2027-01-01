# Tamaševičius (2005) 简单二极管混沌振荡器三维相空间交互实验室

- **项目编号**：`tamasevicius-2005-oscillator-chaos-lab--gem103a9--p14`
- **所属批次**：`20270102-gem-103a9`（槽位 `P14`）
- **分类**：A（视觉艺术与物理数学仿真）
- **入口文件**：`index.html`
- **迭代阶段**：V3（已完成）
- **独立评审数**：1

## 项目简介

基于 Tamaševičius 等人 (2005) 极简二极管非线性电路混沌振荡器的三维自治动力学交互仿真器，附带 verify_tamasevicius.py 验证 a=0.60/0.70/0.80 三组参数均具正最大 Lyapunov 指数（λ₁ = +0.16137 / +0.17426 / +0.17500）且轨道有界（maxR = 7.6770 / 8.8715 / 11.9677）。

## V3 评审修复与复验

独立评审（Reviewer-A）核验方程离散化、RK4 步长稳定性与三参数 Lyapunov 扫描结果全部通过（PASS），冻结 V3。

## 权威参照（≥3）

- [Tamaševičius, A. et al. (2005): Simple chaotic oscillator for educational purposes (European Journal of Physics)](https://doi.org/10.1088/0143-0807/26/1/007)
- [Sprott, J. C. (2010): Elegant Chaos: Algebraically Simple Chaotic Flows (World Scientific)](https://doi.org/10.1142/7183)
- [Strogatz, S. H. (2015): Nonlinear Dynamics and Chaos (2nd ed., CRC Press)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
