# Hastings-Powell 三级食物链茶杯混沌吸引子与李雅普诺夫指数实验室

- **项目编号**: `hastings-powell-foodchain-chaos-lab--gem68q2--p09`（批次 `20261231-gem-68q2` · 槽位 `P09`）
- **类别**: A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**: `index.html`
- **探索研发**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名（真实独立子智能体代码与数据核验）

## 项目简介

纯前端零依赖 Hastings-Powell 三级食物链（资源-消费者-顶级捕食者）茶杯状混沌吸引子交互可视化实验室，配独立 Python RK4+Benettin 最大李雅普诺夫指数验证器，支持自由旋转 3D 投影与 b₁ 参数演化（b₁=2.8/3.0/3.2 实测 λ₁=+0.00617/+0.00717/+0.00748）。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 独立评审员 A 评 PASS_WITH_FIXES：指出前端每 2 步绘制 1 点实际渲染 7,000 点，但 KPI 卡片写为 14,000；建议在 verify_hastings_powell.py 的 math.log(d/eps) 前增加 d>0 守卫。
- **V3**: 将 index.html KPI 卡片更正为 7,000，并在 verify_hastings_powell.py 补齐 d>0 守卫，复跑验证器确认 b₁=2.8/3.0/3.2 全部通过。

## 权威参考资料

- [Hastings, A. & Powell, T. (1991) — Chaos in a Three-Species Food Chain, Ecology 72(3), 896–903](https://doi.org/10.2307/1940591)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems, Meccanica 15, 9–20](https://doi.org/10.1007/BF02128236)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos (2nd ed.), CRC Press](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
