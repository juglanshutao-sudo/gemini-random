# Sprott Case H 极简三维二次混沌吸引子与 Lyapunov 实验室

- **项目 ID**：`sprott-case-h-chaos-lab--gem63j6--p09`
- **所属批次**：`20261231-gem-63j6`（槽位 `P09`）
- **类别**：A · 数学曲线、几何与物理动力交互工作室
- **入口文件**：`index.html`
- **独立评审人数**：1

## 项目简介

交互式 J. C. Sprott (1994) Case H 极简二次自治混沌系统（x'=-y+z², y'=x+ay, z'=x-z）三维相空间投影实验室与 RK4+Benettin 重正交化验证脚本 verify_sprott_h.py。实测参数 a=0.48/0.50/0.52 下最大 Lyapunov 指数 λ₁=+0.09507/+0.13256/+0.15243（maxR=6.060/6.618/5.712），轨线严格有界且呈现稳定正混沌指数。

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：独立评审员 A 评 APPROVE：复跑 verify_sprott_h.py 验证 a=0.48/0.50/0.52 均获得正 λ₁ 与有界吸引子，前端微分方程与 RK4 步进完全一致。
- **V3**：完成元数据与文档归档，通过全仓合规校验。

## 参考资料

- [Sprott, J. C. (1994) — Some simple chaotic flows, Physical Review E 50(2):R647–R650](https://journals.aps.org/pre/abstract/10.1103/PhysRevE.50.R647)
- [Sprott, J. C. (2010) — Elegant Chaos: Algebraically Simple Chaotic Flows, World Scientific](https://sprott.physics.wisc.edu/eligant.htm)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15:9–20](https://link.springer.com/article/10.1007/BF02128236)
