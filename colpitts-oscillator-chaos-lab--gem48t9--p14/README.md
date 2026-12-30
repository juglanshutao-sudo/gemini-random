# Colpitts（1994）晶体管振荡器三维混沌吸引子动力学实验室

- **项目编号**：`colpitts-oscillator-chaos-lab--gem48t9--p14`（Batch 48 / `20261231-gem-48t9` / `P14`）
- **类别**：A. 数学几何与混沌动力学可视化
- **入口文件**：`index.html`
- **探索研发**：否 | **真实需求证据**：否 | **独立评审数**：1

## 项目简介

Kennedy（1994）经典 Colpitts 晶体管电路三维指数非线性混沌振荡器交互实验室，实时展示多视角相轨、散度 -0.70 及 g∈[5,8] 区间 Python 验证正 Lyapunov 指数。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 1 名独立只读评审员审计。
- **V3**：采纳独立评审 #1 建议，将画布缩放由 28.0 下调至 24.0 消除 g=8.0 时左缘裁剪，verify_colpitts.py 验证 g∈[5,8] 均具正 λ₁。

## 真实权威参照

- [M. P. Kennedy, Chaos in the Colpitts Oscillator (IEEE Trans. Circuits Syst. I, 1994)](https://ieeexplore.ieee.org/document/331545)
- [Maggio, De Feo & Kennedy, Nonlinear Analysis of the Colpitts Oscillator (IEEE TCAS-I, 1999)](https://ieeexplore.ieee.org/document/788611)
- [Wikipedia: Colpitts Oscillator](https://en.wikipedia.org/wiki/Colpitts_oscillator)
