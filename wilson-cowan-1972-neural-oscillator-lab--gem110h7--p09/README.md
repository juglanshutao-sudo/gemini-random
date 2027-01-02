# Wilson-Cowan (1972) 兴奋-抑制神经群振荡与极限环实验室

- **项目 ID**: `wilson-cowan-1972-neural-oscillator-lab--gem110h7--p09`
- **批次**: `20270102-gem-110h7`（槽位 `P09`，类别 `A · 数学几何与动力学可视化`）
- **入口文件**: `index.html`
- **探索研发项目**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名独立只读子智能体

## 项目概述

经典 Wilson-Cowan (1972) 兴奋-抑制神经群非线性 ODE 相平面交互实验室（RK4, dt=0.02, 4000+4000 步），动态展示外部输入 P 穿越 Hopf 分岔形成极限环的全过程；Python 校验器实测 P=1.0 静息稳态（ΔE=0.00000）、P=1.5 强极限环（ΔE=0.14161, ΔI=0.17047）、P=2.0 高频衰减（ΔE=0.00219）。

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 1 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 根据独立评审修复：将 HTML 前端 RK4 预热与采样步长从 2500+2500 对齐至 verify_wilson_cowan.py 的 4000+4000 步，并补充 E/I 相平面坐标轴与刻度标签。

## 权威参照（≥3）

- [Wilson & Cowan (1972): Excitatory and Inhibitory Interactions in Localized Populations of Model Neurons (Biophysical Journal)](https://doi.org/10.1016/S0006-3495(72)86068-5)
- [Scholarpedia: Wilson-Cowan model](http://www.scholarpedia.org/article/Wilson-Cowan_model)
- [Ermentrout & Terman (2010): Mathematical Foundations of Neuroscience (Springer)](https://link.springer.com/book/10.1007/978-0-387-87708-2)
