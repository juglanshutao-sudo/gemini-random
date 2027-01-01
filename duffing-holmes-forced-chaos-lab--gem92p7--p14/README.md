# Duffing-Holmes 受迫双阱混沌振子与频闪庞加莱截面交互实验室

- **项目编号**：`duffing-holmes-forced-chaos-lab--gem92p7--p14`
- **批次号**：`20270101-gem-92p7`（槽位 `P14`）
- **分类**：A — 数学/几何/物理交互工作室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目概述与实测结果

模拟受迫双阱 Duffing-Holmes 方程 x'' + δx' - x + x³ = γcos(ωt)，实时绘制相空间 (x, v)、周期频闪庞加莱映射与 Benettin 最大李雅普诺夫指数，配套 verify_duffing.py 核验 γ=0.30/0.35/0.38 三组混沌预设（λ₁=+0.12352/+0.17592/+0.13120）。

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 1 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：独立子智能体评审一次性 PASS；verify_duffing.py 复核三组驱动幅值预设均稳定呈现正 λ₁，频闪截面与相轨线渲染一致。

## 真实权威参照

- [P. Holmes, A Nonlinear Oscillator with a Strange Attractor (Phil. Trans. R. Soc. A, 1979)](https://royalsocietypublishing.org/doi/10.1098/rsta.1979.0068)
- [S. H. Strogatz, Nonlinear Dynamics and Chaos (Westview / CRC Press)](https://www.routledge.com/Nonlinear-Dynamics-and-Chaos/Strogatz/p/book/9780813349107)
- [J. Guckenheimer & P. Holmes, Nonlinear Oscillations, Dynamical Systems, and Bifurcations of Vector Fields](https://link.springer.com/book/10.1007/978-1-4612-1140-2)
