# Dadras-Momeni (2010) 多卷混沌吸引子 RK4 交互动力学实验室

- **项目编号**：`dadras-2010-multi-scroll-chaos-lab--gem108f5--p14`
- **所属批次**：`20270102-gem-108f5`（P14 / 数学几何与动力学可视化）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成 · 1 名独立评审）

## 项目简介

基于 Dadras & Momeni (2010) 五参数三维多卷混沌系统的交互 3D 轨迹可视化与 Benettin Lyapunov 指数验证器（verify_dadras.py 实测 c=1.7/2.0/2.3 对应 λ₁=+0.3886/+0.6372/+0.8176）。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：1 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用独立评审修复：将网页中 LYAP_REF 的字符串查找替换为浮点容差精确匹配（|c-k|<1e-6）并复验 Python 验证器。

## 权威参照

- [S. Dadras, H. R. Momeni (2010): A novel three-dimensional autonomous chaotic system generating two, three and four-scroll attractors (Physics Letters A)](https://doi.org/10.1016/j.physleta.2009.07.088)
- [G. Benettin et al. (1980): Lyapunov characteristic exponents for smooth dynamical systems](https://doi.org/10.1007/BF02128236)
- [Wikipedia: Chaos theory — Lyapunov exponent](https://en.wikipedia.org/wiki/Lyapunov_exponent)
