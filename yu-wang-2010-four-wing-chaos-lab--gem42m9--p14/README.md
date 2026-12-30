# 3D 四翼混沌吸引子（Wang–Yu–Wang 4-Wing）相空间实验室

- **项目编号**：`yu-wang-2010-four-wing-chaos-lab--gem42m9--p14`（批次 `20261231-gem-42m9` / 槽位 `P14`）
- **分类**：`A` — 交互式数学几何与动力学实验室
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否

## 项目简介

V3 按独立评审 CRITICAL 意见彻底替换为真实 3D 四翼混沌系统（ẋ=ax+yz, ẏ=bx+cy-xz, ż=-z-xy），verify_yuwang.py 严格验证 5 个平衡点、单轨遍历全部 4 象限翼、全滑块有界及 λ₁(a=0.20)=0.0816>0。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 1 名独立只读子智能体评审。
- **V3**：响应 Reviewer #1 CRITICAL 缺陷（V1 方程线性同构于 2 翼 Lorenz 系统），彻底重构为真实 5 平衡点 4 翼系统并在 verify_yuwang.py 中新增 5 平衡点与四象限遍历硬断言。

## 权威参考资料

- [Wang, Sun, Cang & Chen (2009) — Generating four-wing chaotic attractors, Chaos Solitons & Fractals](https://doi.org/10.1016/j.chaos.2008.09.048)
- [Yu, Wang & Leung (2010) — A novel four-wing chaotic attractor and its circuit implementation](https://doi.org/10.1142/S0218127410026927)
- [Sprott, J. C. — Strange Attractors & Chaotic Systems](https://sprott.physics.wisc.edu/chaos/)
