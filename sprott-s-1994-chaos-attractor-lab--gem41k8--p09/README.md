# Sprott Case S (1994) 耗散混沌吸引子实验室

- **项目 ID**：`sprott-s-1994-chaos-attractor-lab--gem41k8--p09`
- **批次**：`20261231-gem-41k8`（槽位 `P09`）
- **分类**：A — 交互数学曲线与混沌动力学可视化
- **入口文件**：`index.html`
- **独立评审数**：1
## 简介

交互式 RK4 仿真 Sprott Case S 最小二次混沌系统 ẋ=-x-4y, ẏ=x+z², ż=a+x（恒定散度 ∇·F=-1），附 Python 数值验证脚本确认参数区间 [0.85, 1.01] 全部有界且 λ₁(1.00)=0.1422>0。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `index.html` 核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员代码/安全/统计审计。
- **V3**：V2 独立评审指出前端展示 λ₁≈0.129 与 verify_sprott_s.py 实测 0.1422 不一致（MINOR）；V3 将前端显示同步更新为 λ₁≈0.142，Node vm 与 Python 17/17 有界校验全通过。

## 权威参照

- [Sprott, J. C. (1994) — Some simple chaotic flows, Phys. Rev. E 50, R647](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott's Elegant Chaos — Case S Reference](https://sprott.physics.wisc.edu/chaos/abschaos.htm)
- [Scholarpedia — Lyapunov Exponents](https://www.scholarpedia.org/article/Lyapunov_exponents)
