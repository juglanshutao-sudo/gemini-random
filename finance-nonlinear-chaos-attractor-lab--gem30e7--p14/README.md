# 三维非线性金融混沌系统（Ma & Chen 2001）吸引子与李雅普诺夫实验室

- **项目编号**: `finance-nonlinear-chaos-attractor-lab--gem30e7--p14`
- **所属批次**: `20261230-gem-30e7` (`P14`)
- **类别**: `F` — 三维非线性混沌吸引子与动力系统实验室
- **入口文件**: `index.html`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `否`

## 简介

交互式模拟 Ma & Chen (2001) 三维非线性金融混沌系统（利率 x、投资需求 y、价格指数 z：dx/dt=z+(y-a)x, dy/dt=1-by-x², dz/dt=-x-cz），采用 RK4（dt=0.01）与 step-0 Benettin 瞬态重归一化，配套 verify_finance_chaos.py 验证 25/25 滑块网格点有界（默认 λ₁=0.0427）。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #3 PASS：确认 JS 与 Python ODE/RK4/step-0 Benettin 实现逐项一致，25/25 参数网格有界（max_r∈[2.86, 3.58]），24/25 点呈正李雅普诺夫指数且投影无画布裁切。

## 权威参考资料

- [Ma, J. H. & Chen, Y. S. (2001). Study for the bifurcation topological structure and the global complicated character of a kind of nonlinear finance system. Applied Mathematics and Mechanics, 22.](https://doi.org/10.1007/BF02437847)
- [Benettin, G. et al. (1980). Lyapunov Characteristic Exponents for smooth dynamical systems. Meccanica, 15.](https://doi.org/10.1007/BF02128236)
- [Strogatz, S. H. (2015). Nonlinear Dynamics and Chaos (2nd ed.). Westview Press.](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
