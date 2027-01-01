# Colpitts 振荡器混沌动力学与 Benettin 李雅普诺夫指数交互实验室

- **项目编号**：`colpitts-oscillator-chaos-lab--gem92p7--p09`
- **批次号**：`20270101-gem-92p7`（槽位 `P09`）
- **分类**：A — 数学/几何/物理交互工作室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目概述与实测结果

基于 Kennedy (1994) 无量纲 BJT Colpitts 振荡器三维非线性常微分方程组，提供 3D 相轨线、z=0 庞加莱截面、实时 Benettin 最大李雅普诺夫指数 λ₁ 估算及配套 Python 数值验证脚本 verify_colpitts.py。

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 1 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：根据独立评审（NEEDS_FIX 严重缺陷）将前端 deriv()、页面公式与初值 [0.02, 0.01, 0.01] 完全对齐 verify_colpitts.py 中的 Kennedy (1994) 方程；Node VM 20,000 步复验 Q=1.30/1.38/1.45 均严格有界（maxR=79.46/74.27/70.79，resets=0）且稳定呈现正李雅普诺夫指数。

## 真实权威参照

- [M. P. Kennedy, Chaos in the Colpitts Oscillator (IEEE Trans. Circuits Syst. I, 1994)](https://ieeexplore.ieee.org/document/331545)
- [G. Maggio et al., Nonlinear Analysis of the Colpitts Oscillator (IEEE TCAS-I, 1999)](https://ieeexplore.ieee.org/document/788611)
- [G. Benettin et al., Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica, 1980)](https://link.springer.com/article/10.1007/BF02128236)
