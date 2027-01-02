# P09 · Rössler (1979) 4D 超混沌系统相空间与耦合 RK4 Lyapunov 谱实验室

- **项目 ID**: `roessler-hyperchaos-1979-4d-lab--gem113k0--p09`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `A` — 动力学系统与数值物理可视化
- **入口文件**: `index.html`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `1`

## 项目简介

纯前端 Canvas 4D 超混沌相空间交互可视化与耦合 RK4+QR 正交化 Lyapunov 谱验证器，精确复现 Rössler (1979) 经典超混沌吸引子（d=0.045/0.050/0.053 均双正 Lyapunov 指数且 Liouville 散度迹残差 |Σλ−⟨div⟩|≤0.0239）。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（B）拦截严重数值缺陷（Needs-Fix）：前端 dt=0.015 过大且预设 d=0.04/0.06 会数值发散；Python 验证器切空间使用前向欧拉而非耦合 RK4。
- **V3**: 前端步长降至 dt=0.005、加发散保护并将预设调整为经验证的有界超混沌区间 d=0.045/0.050/0.053；Python 验证器升级为耦合 RK4 并通过全部 3 组预设的双正 LE 与 Liouville 迹恒等式校验。

## 权威参照（≥3）

- [Rössler, O. E. (1979) — An Equation for Hyperchaos, Physics Letters A 71(2–3)](https://doi.org/10.1016/0375-9601(79)90150-6)
- [Benettin, G. et al. (1980) — Lyapunov Characteristic Exponents for Smooth Dynamical Systems](https://doi.org/10.1007/BF02128236)
- [Scholarpedia — Hyperchaos](http://www.scholarpedia.org/article/Hyperchaos)
