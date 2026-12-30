# Aizawa-Langford 环面破裂混沌吸引子实验室

- **项目 ID**：`aizawa-langford-torus-chaos-lab--gem41k8--p14`
- **批次**：`20261231-gem-41k8`（槽位 `P14`）
- **分类**：A — 交互数学曲线与混沌动力学可视化
- **入口文件**：`index.html`
- **独立评审数**：1
## 简介

交互式 3D 投影仿真 Aizawa-Langford 环面破裂混沌系统（b=0.7, c=0.6, d=3.5, e=0.25, f=0.1），支持参数 a 调节与视角旋转，经 verify_langford.py 验证 [0.85, 1.05] 全部 21 档有界且 λ₁(0.95)=0.0956>0。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `index.html` 核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员代码/安全/统计审计。
- **V3**：V2 独立评审 PASS：确认方程、参数滑块有界性（21/21）及前端 λ₁≈0.096 与 verify_langford.py（0.0956）完全一致。

## 权威参照

- [Langford, W. F. (1984) — Numerical studies of torus bifurcations, Int. Series Numer. Math. 70](https://link.springer.com/chapter/10.1007/978-3-0348-6256-1_19)
- [Aizawa, Y. (1982) — Global Aspects of the Dissipative Dynamical Systems, Prog. Theor. Phys. 68(1)](https://academic.oup.com/ptp/article/68/1/64/1848050)
- [DynamicMath — Aizawa Attractor Reference](https://www.dynamicmath.xyz/strange-attractors/)
