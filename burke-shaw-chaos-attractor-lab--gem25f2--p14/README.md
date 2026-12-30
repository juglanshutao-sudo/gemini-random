# Burke-Shaw (1981) 耗散混沌吸引子实验室 (`burke-shaw-chaos-attractor-lab--gem25f2--p14`)

- **批次**：`20261230-gem-25f2`（槽位 `P14`）
- **类别**：`F` — 混沌动力学与数值物理实验
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 简介
交互式 3D 渲染 Burke-Shaw (1981) 混沌吸引子（dx=-s(x+y), dy=-y-sxz, dz=sxy+v），展示经典参数 s=10, v=4.272 下的散度 -(s+1)=-11、对称平衡点与 Benettin 李雅普诺夫指数 λ₁≈0.692。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 1 名独立子智能体只读代码与方法学审查。
- **V3**：应用 V2 评审 #3 建议：将 v 滑块步长修正为 step=0.002 以防浏览器将经典值 4.272 吸附至 4.3，并将 verify_burke_shaw.py 扩展至 s∈{8,10,12}×v∈{2,4.272,6} 全 9 组参数验证通过。

## 参考资料
- [Shaw (1981), Strange Attractors, Chaotic Behavior, and Information Flow, Z. Naturforsch. A](https://www.degruyter.com/document/doi/10.1515/zna-1981-0115/html)
- [Burke-Shaw Attractor — Chaotic Systems Catalog (Sprott)](https://sprott.physics.wisc.edu/chaos/comchaos.htm)
- [Runge-Kutta Methods (RK4) — Wikipedia](https://en.wikipedia.org/wiki/Runge%E2%80%93Kutta_methods)
