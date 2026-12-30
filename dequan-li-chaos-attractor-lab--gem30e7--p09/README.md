# Dequan Li 三卷混沌吸引子三维投影与 Benettin 李雅普诺夫实验室

- **项目编号**: `dequan-li-chaos-attractor-lab--gem30e7--p09`
- **所属批次**: `20261230-gem-30e7` (`P09`)
- **类别**: `F` — 三维非线性混沌吸引子与动力系统实验室
- **入口文件**: `index.html`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `否`

## 简介

实时积分与三维投影展示 Dequan Li (2008) 三卷混沌系统（dx/dt=a(y-x)+dxz, dy/dt=kx+fy-xz, dz/dt=cz+xy-ex²），前后端统一采用 RK4（dt=0.001）与 step-0 Benettin 瞬态重归一化算法，配套 verify_dequan_li.py 验证 25/25 滑块网格点有界（默认 λ₁=0.1504）。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #3 PASS：确认 JS 与 Python ODE/RK4/step-0 Benettin 实现逐项一致，25/25 参数网格有界（max_r∈[188.25, 359.27]），默认投影无画布裁切。

## 权威参考资料

- [Li, D. (2008). A three-scroll chaotic attractor. Physics Letters A, 372(4), 387-393.](https://doi.org/10.1016/j.physleta.2007.07.045)
- [Benettin, G. et al. (1980). Lyapunov Characteristic Exponents for smooth dynamical systems. Meccanica, 15.](https://doi.org/10.1007/BF02128236)
- [Sprott, J. C. (2010). Elegant Chaos: Algebraically Simple Chaotic Flows.](https://www.worldscientific.com/worldscibooks/10.1142/7183)
