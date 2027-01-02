# Wang-Sun (2010) 四翼混沌吸引子 RK4 交互动力学实验室

- **项目编号**：`wang-sun-2010-four-wing-chaos-lab--gem108f5--p09`
- **所属批次**：`20270102-gem-108f5`（P09 / 数学几何与动力学可视化）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成 · 1 名独立评审）

## 项目简介

基于 Wang & Sun (2010) 三维二次自治四翼混沌系统（dx=ax+cyz, dy=bx+dy-xz, dz=ez+fxy）的交互 3D 投影与最大 Lyapunov 指数 Benettin 数值验证实验室（verify_wang_sun.py 实测 a=0.20 时 λ₁=+0.06879）。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：1 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用独立评审修复：将网页中 LYAP_REF 的字符串截断查找替换为浮点容差精确匹配（|a-k|<1e-6）并复验 Python 验证器。

## 权威参照

- [Z. Wang, Y. Sun, B. J. van Wyk, G. Qi, M. A. van Wyk (2010): A 3-D four-wing attractor and its analysis (Brazilian Journal of Physics)](https://doi.org/10.1590/S0103-97332010000100004)
- [G. Benettin et al. (1980): Lyapunov characteristic exponents for smooth dynamical systems](https://doi.org/10.1007/BF02128236)
- [Wikipedia: Multiscroll attractor](https://en.wikipedia.org/wiki/Multiscroll_attractor)
