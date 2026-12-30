# Arneodo (1981) 三阶加加速度混沌吸引子实验室 (`arneodo-jerk-chaos-attractor-lab--gem25f2--p09`)

- **批次**：`20261230-gem-25f2`（槽位 `P09`）
- **类别**：`F` — 混沌动力学与数值物理实验
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 简介
交互式 3D 渲染 Arneodo (1981) 三阶 Jerk 混沌系统（x''' + c x'' + b x' + a x - d x³ = 0），实时计算散度 ∇·f=-1、非零平衡点 (±√(-a),0,0) 与 Benettin 最大李雅普诺夫指数，附全步长 RK4 有界性验证器。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 1 名独立子智能体只读代码与方法学审查。
- **V3**：修复 V2 评审 #3 发现的 MAJOR 逃逸漏洞：原滑块区间 [-6.0,-4.5] 在 a=-5.8 发生吸引域逃逸，现收紧为全步长验证有界区间 [-5.7,-4.5]，verify_arneodo.py 覆盖全部 13 个 0.1 步长点并全部 PASS。

## 参考资料
- [Arneodo, Coullet & Tresser (1981), Possible new strange attractors with spiral structure, Commun. Math. Phys.](https://link.springer.com/article/10.1007/BF01209312)
- [Sprott (2010), Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/eligchaos.htm)
- [Benettin et al. (1980), Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://link.springer.com/article/10.1007/BF02128236)
