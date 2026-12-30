# 高阶重心多项式插值与龙格现象（Chebyshev vs 等距 vs 三次样条）12 种子对照实验室

- **项目 ID**：`barycentric-chebyshev-equispaced-interp-lab--gem41k8--p13`
- **批次**：`20261231-gem-41k8`（槽位 `P13`）
- **分类**：D — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论**：`部分成立`

## 简介

在 N=25 节点、12 种子下对比第二类 Chebyshev 重心插值、等距重心插值、自然三次样条与分段线性插值。Chebyshev 相对等距节点误差直降 4 个数量级（-2.025 vs +2.005，t=-71.13；C0 折点 -1.419 vs +2.608，t=-37.12），但两类场景下自然三次样条均更优（-2.585 与 -1.659）。官方结论：部分成立。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `experiment.py` 核心实现与自动化测试/基准实验。
- **V2**：完成 3 名独立只读评审员代码/安全/统计审计。
- **V3**：3 名独立评审一致确认『部分成立』结论诚实严谨；V3 按建议将 Chebyshev 权重升级为 O(n) 闭式精确公式 (-1)^j·{0.5, 1}，全量复验结果一致无漂移。

## 权威参照

- [Berrut, J.-P. & Trefethen, L. N. (2004) — Barycentric Lagrange Interpolation, SIAM Review 46(3)](https://epubs.siam.org/doi/10.1137/S0036144502417715)
- [Trefethen, L. N. (2013) — Approximation Theory and Approximation Practice, SIAM](https://people.maths.ox.ac.uk/trefethen/ATAP/)
- [Higham, N. J. (2004) — The numerical stability of barycentric Lagrange interpolation, IMA JNA](https://academic.oup.com/imajna/article/24/4/547/659976)
