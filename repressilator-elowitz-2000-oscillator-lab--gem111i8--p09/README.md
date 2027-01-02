# Elowitz & Leibler (2000) Repressilator 合成基因振荡器动力学实验室

- **项目 ID**: `repressilator-elowitz-2000-oscillator-lab--gem111i8--p09`
- **所属批次**: `20270102-gem-111i8`（槽位 `P09`，类别 `A · 解析几何与非线性动力学仿真`）
- **入口文件**: `index.html`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

复现 Elowitz & Leibler (Nature 2000) 经典 6 维三基因环状负反馈 Repressilator ODE 系统（mRNA m_i 与蛋白 p_i，Hill 系数 n、转录速率 α、衰减比 β），提供实时 RK4 时序波形与三维蛋白相空间投影。配套 verify_repressilator.py 验证 α=50/216/500 下振幅 28.8616/141.5995/347.9408 与周期 T=8.8033/11.5015/13.0945。

## 运行方式

直接在现代浏览器中打开 `index.html` 即可交互运行（零外部构建依赖）。

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）直接给出 PASS：ODE 方程、Hill 抑制项、RK4 步长与 Python 验证器数值完全吻合。
- **V3**: 保持代码与验证脚本一致，复跑 verify_repressilator.py 全项通过。

## 权威参照（≥ 3 条）

- [Elowitz, M. B. & Leibler, S. (2000) — A synthetic oscillatory network of transcriptional regulators (Nature, 403, 335–338)](https://doi.org/10.1038/35002125)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos (2nd ed., Limit Cycles & Hopf Bifurcation)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
- [Del Vecchio, D. & Murray, R. M. (2014) — Biomolecular Feedback Systems (Princeton University Press)](https://www.cds.caltech.edu/~murray/bfs/)
