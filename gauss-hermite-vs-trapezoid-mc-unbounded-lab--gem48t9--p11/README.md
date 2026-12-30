# Gauss-Hermite 求积 vs 截断梯形法、Simpson 与重要性采样无界积分探索实验

- **项目编号**：`gauss-hermite-vs-trapezoid-mc-unbounded-lab--gem48t9--p11`（Batch 48 / `20261231-gem-48t9` / `P11`）
- **类别**：D. 探索性科学计算与算法假设检验
- **入口文件**：`experiment.py`
- **探索研发**：是 | **真实需求证据**：否 | **独立评审数**：3
- **官方实验结论**：`有条件成立`

## 项目简介

12 种子严格等评估预算（N=21）无界高斯加权积分对照实验：光滑解析被积函数下 Gauss-Hermite（-5.58）显著优于截断梯形（-4.11）、Simpson（-1.79）与重要性采样（-0.65）；非光滑折点+跳跃被积函数下退化至统计持平（-1.40 vs -1.41）。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 3 名独立只读评审员审计。
- **V3**：3 名独立评审一致 PASS，解析基准与 scipy.integrate.quad 误差 ≤8.88e-16，0/12 下界截断，官方结论：有条件成立。

## 真实权威参照

- [Trefethen & Weideman, The Exponentially Convergent Trapezoidal Rule (SIAM Review, 2014)](https://epubs.siam.org/doi/10.1137/130932132)
- [NIST DLMF §3.5: Quadrature (Gauss-Hermite)](https://dlmf.nist.gov/3.5)
- [NumPy Documentation: numpy.polynomial.hermite.hermgauss](https://numpy.org/doc/stable/reference/generated/numpy.polynomial.hermite.hermgauss.html)
