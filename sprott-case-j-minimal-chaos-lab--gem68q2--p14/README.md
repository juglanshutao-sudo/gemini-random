# Sprott Case J 极简二次非线性混沌系统与李雅普诺夫指数实验室

- **项目编号**: `sprott-case-j-minimal-chaos-lab--gem68q2--p14`（批次 `20261231-gem-68q2` · 槽位 `P14`）
- **类别**: A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**: `index.html`
- **探索研发**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名（真实独立子智能体代码与数据核验）

## 项目简介

纯前端零依赖 Sprott Case J 极简混沌系统（x'=az, y'=-ay+z, z'=-x+y+y²）3D 交互可视化实验室与独立 Python RK4+Benettin 李雅普诺夫指数验证器，揭示经典参数 a=2.0（λ₁=+0.08024）与 a=1.9（λ₁=+0.10229）的强混沌吸引子及 a=2.1（λ₁=-0.00124）的周期窗口转变。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 独立评审员 A 评 PASS_WITH_FIXES：指出 verify_sprott_j.py 第 6 行硬编码 -2.0*y+z，与 index.html 第 55 行 -a*y+z 不一致；建议在 math.log(d/eps) 前加 d>0 守卫。
- **V3**: 将 verify_sprott_j.py 统一修正为 -a*y+z 并补齐 d>0 守卫；复跑验证器发现真实的动力学特征：a=1.9/2.0 为混沌（λ₁=+0.10229/+0.08024），a=2.1 进入有界周期窗口（λ₁=-0.00124，maxR=27.125），据此更新断言并通过全部验证。

## 权威参考资料

- [Sprott, J. C. (1994) — Some Simple Chaotic Flows, Physical Review E 50(2), R647–R650](https://doi.org/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://doi.org/10.1142/7183)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15, 9–20](https://doi.org/10.1007/BF02128236)
