# Devaney Gingerbreadman 姜饼人映射分段线性混沌与六边形稳定岛实验室

- **项目编号**：`P14` (`gingerbreadman-map-chaos-lab--gem66n9--p14`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：E · 混沌动力系统与离散映射分析
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

Devaney (1988) 分段线性保面积混沌映射（x_{n+1}=1-y_n+|x_n|, y_{n+1}=x_n）相空间交互实验室，清晰呈现混沌海（λ₁≈+0.077）与周期稳定岛（不动点 (1,1) 处 λ₁=0）共存现象，附 verify_gingerbread.py 自动阈值断言校验器。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 A 评 PASS_WITH_MINOR_FIXES：核验分段雅可比 det(J)≡+1 与混沌海/周期岛 Lyapunov 指数数值正确，建议在 verify_gingerbread.py 增加显式 assert 阈值断言。
- **V3**：已在 verify_gingerbread.py 中增加混沌海 λ₁>0.05 与周期岛 |λ₁|<1e-4 显式断言并复跑通过。

## 权威参照（≥3）

- [Devaney, R. L. (1988) — Fractal Patterns Arising in Chaotic Dynamical Systems, in The Science of Fractal Images, Springer](https://doi.org/10.1007/978-1-4612-3784-6_3)
- [MathWorld — Gingerbreadman Map (Weisstein, E. W.)](https://mathworld.wolfram.com/GingerbreadmanMap.html)
- [Alligood, K. T., Sauer, T. D., & Yorke, J. A. (1996) — Chaos: An Introduction to Dynamical Systems, Springer](https://doi.org/10.1007/b97589)
