# P14 · 弹性摆（弹簧-摆 2:1 参数共振）辛几何哈密顿混沌实验室

- **项目 ID**: `elastic-pendulum-hamiltonian-chaos-lab--gem113k0--p14`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `A` — 动力学系统与数值物理可视化
- **入口文件**: `index.html`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `1`

## 项目简介

纯前端 Canvas 与 Python 4 阶 Yoshida 辛积分器实验平台，实时模拟二维弹性摆的 2:1 径向-摆角参数共振能量交换与混沌轨道；3 组能量预设下能量守恒漂移 max|ΔH|≤1.86e-8，最大 Lyapunov 指数 λ1=+0.03062/+0.01090/+0.00698。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（B）给出 PASS：4 阶 Yoshida 辛积分能量守恒（max|ΔH|≤1.86e-8）与三组预设正 Lyapunov 指数均真实复现。
- **V3**: 保留经验证的辛积分器实现并完成最终元数据与目录归档。

## 权威参照（≥3）

- [Yoshida, H. (1990) — Construction of Higher Order Symplectic Integrators, Physics Letters A 150(5–7)](https://doi.org/10.1016/0375-9601(90)90092-3)
- [Lynch, P. (2002) — Resonant Motions of the Three-Dimensional Elastic Pendulum](https://doi.org/10.1016/S0020-7462(00)00121-9)
- [Hairer, E., Lubich, C. & Wanner, G. (2006) — Geometric Numerical Integration (Springer)](https://link.springer.com/book/10.1007/3-540-30666-8)
