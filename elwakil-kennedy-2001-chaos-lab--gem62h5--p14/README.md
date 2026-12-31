# Elwakil-Kennedy (2001) 分段线性双涡卷混沌振荡器实验室

- **项目编号**：`elwakil-kennedy-2001-chaos-lab--gem62h5--p14`（批次 `20261231-gem-62h5` · 槽位 `P14`）
- **分类**：A · 数学曲线、混沌动力学与交互几何工作室
- **入口文件**：`index.html`
- **探索研发**：否 ｜ **真实需求证据**：否 ｜ **独立评审数**：1

## 项目摘要

交互式 3D 演示 Elwakil & Kennedy (2001) 基于符号函数分段线性切换的自治双涡卷混沌电路模型，配套独立 Python 校验脚本 verify_elwakil.py。三组阻尼参数实测最大 Lyapunov 指数与吸引子半径：a=0.72 时 λ₁=+0.10982 (maxR=2.381)、a=0.80 时 λ₁=+0.06251 (maxR=2.378)、a=0.85 时 λ₁=+0.07698 (maxR=2.324)。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：独立运行 verify_elwakil.py 复核全部三组参数下的正 Lyapunov 指数与轨道有界性，确认分段线性切换与 3D 渲染实现准确。
- **V3**：完成元数据与文档归档并通过合规校验。

## 权威参照

- [Elwakil, A. S. & Kennedy, M. P. (2001) — Construction of classes of circuit-independent chaotic oscillators using passive-only nonlinear devices, IEEE TCAS-I 48(3):289–307](https://ieeexplore.ieee.org/document/915386)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://www.worldscientific.com/worldscibooks/10.1142/7183)
- [Wolf, A. et al. (1985) — Determining Lyapunov exponents from a time series, Physica D 16(3):285–317](https://www.sciencedirect.com/science/article/pii/0167278985900119)
