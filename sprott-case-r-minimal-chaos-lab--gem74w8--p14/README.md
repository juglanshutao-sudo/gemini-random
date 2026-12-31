# P14 · Sprott Case R 极简三维混沌吸引子与 Benettin λ₁ 实验室

- **项目 ID**：`sprott-case-r-minimal-chaos-lab--gem74w8--p14`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：A · 交互几何、混沌动力学与可视化实验室
- **状态**：已完成（V3）
- **独立评审人数**：1 名
- **入口文件**：`index.html`
## 项目简介

基于 J. C. Sprott (1994) Case R 极简三维混沌系统（dx/dt=a−y, dy/dt=0.4+z, dz/dt=x·y−z）的交互相空间与 Benettin λ₁ 实验室，配套 verify_sprott_r.py 实测 a=0.88/0.89/0.90 时 λ₁=+0.01408/+0.03332/+0.06537（maxR=11.866/13.894/16.348），清晰展示混沌强度随参数 a 递增。

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：独立评审员 A 评 PASS_WITH_MINOR：核验三组参数正 Lyapunov 指数与有界轨道准确；指出滑块步长 0.005 但 UI 显示用 a.toFixed(2) 导致末尾 5 被舍入，且预设按钮未按升序排列。
4. **V3（修复与复验）**：将 UI 参数显示精度升级为 a.toFixed(3)，并将预设按钮重排为 0.88 / 0.89 / 0.90 升序。

## 运行方式

在浏览器打开 `index.html` 交互调节参数 a；运行 `python3 verify_sprott_r.py` 复现 Benettin λ₁ 数值结果。

## 权威参考资料

- [Sprott, J. C. (1994) — Some simple chaotic flows, Phys. Rev. E 50(2), R647](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. — Elegant Chaos: Algebraically Simple Chaotic Flows](https://sprott.physics.wisc.edu/chaos/elegchaos.htm)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://link.springer.com/article/10.1007/BF02128236)
