# Zhou-Wu (2008) 混沌吸引子 RK4 仿真与最大李雅普诺夫指数实验室

- **项目 ID**: `zhou-wu-chaotic-attractor-lab--gem109g6--p09`
- **批次 / 槽位**: `20270102-gem-109g6` / `P09`
- **类别**: `A` (数学几何与动力学可视化)
- **入口文件**: `index.html`
- **独立评审人数**: `1`
- **当前阶段**: `V3 (已完成)`

## 项目概述

基于四阶 Runge-Kutta (RK4) 与 Benettin 切向量重正化交互模拟 Zhou et al. (2008) 三维自治混沌系统，实时展示 3D 旋转投影、最大李雅普诺夫指数 λ₁、耗散散度 −(a+c) 与三个平衡点，并附 Python 离线校验脚本（b=14/16/18 实测 λ₁=+0.35687/+0.35200/+0.15468）。

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 1 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用独立评审修复：在 verify_zhou_wu.py 中加入 d==0 除零保护；网页端依据 res.maxR 动态缩放画布防止高 b 预设裁切，并完整显示平衡点 (0,0,0) 与 (±√(bc), ±√(bc), b)。

## 权威参照

- [Zhou, Wu & Li (2008): A new chaotic system and its synchronization (Chaos, Solitons & Fractals)](https://doi.org/10.1016/j.chaos.2006.06.096)
- [Benettin et al. (1980): Lyapunov Characteristic Exponents for smooth dynamical systems](https://doi.org/10.1007/BF02128236)
- [Wikipedia: Lyapunov Exponent](https://en.wikipedia.org/wiki/Lyapunov_exponent)
