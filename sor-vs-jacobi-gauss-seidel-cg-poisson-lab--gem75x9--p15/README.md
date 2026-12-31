# SOR (ω*) vs Jacobi / Gauss-Seidel / Conjugate Gradient 2D Poisson 探索实验

- **项目编号**：`sor-vs-jacobi-gauss-seidel-cg-poisson-lab--gem75x9--p15`（Batch `20270101-gem-75x9` / `P15`）
- **类别**：D · 探索性算法与系统科学基准实验
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

12 种子（N=24×24 网格 576 未知数, tol=1e-6, df=11, t_crit=2.201）二维椭圆 PDE 迭代求解器探索实验：在 SPD Poisson 工况下，最优松弛红黑 SOR（ω*=1.7773）仅需 76.9 次迭代（3.50 ms），较 Gauss-Seidel（872.2 次, t=-2386）与 Jacobi（1700.0 次, t=-2183.8）实现 11×–22× 迭代加速，仅略逊于 CG（63.8 次, 1.07 ms）；但在非对称迎风对流扩散工况（βh=1.2）下标准 CG 100% 发散/失效（3000 次, 0% 收敛），而 SOR 仍以 34.1 次迭代（1.53 ms）100% 稳定收敛。官方结论：有条件成立。

## 探索性研发假设与结论

- **核心假设**：在二维 SPD Poisson 方程中，采用理论最优松弛因子 ω* 的 SOR 迭代次数显著低于 Jacobi 和 Gauss-Seidel，虽略慢于 Conjugate Gradient，但在引入非对称迎风对流项（βh=1.2）导致标准 CG 失效时，SOR 仍能保持 100% 稳定快速收敛。
- **失败判据**：若 SPD 下 SOR 迭代次数未显著少于 GS/Jacobi，或非对称工况下 SOR 未达 100% 收敛或 CG 未失效，则假设不成立。
- **官方结论**：**有条件成立**

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）综合评 NEEDS_FIX：核验 Young 最优松弛因子 ω*=2/(1+sin(π/(N+1))) 与双工况对比准确；指出 solve_jacobi 每 5 步检查残差而 solve_sor 每步检查导致墙钟计时口径不对等，且 docstring 中 `beta=12` 应注明 `beta*h=1.2 (beta=30)`。
- **V3**：将目录规范归位至仓库根目录；统一 solve_jacobi 为每步检查相对残差（对齐计时与迭代精度：SPD 1700.0 次、对流扩散 325.5 次），修正 docstring，重跑 12 种子实验并视觉复验更新后的 benchmark_plot.png 清晰无遮挡。

## 权威参考资料

- [Young, D. M. (1954) — Iterative Methods for Solving Partial Difference Equations of Elliptic Type, Trans. AMS](https://doi.org/10.1090/S0002-9947-1954-0059635-7)
- [Saad, Y. (2003) — Iterative Methods for Sparse Linear Systems (2nd ed.), SIAM](https://www-users.cse.umn.edu/~saad/IterMethBook_2ndEd.pdf)
- [Hestenes, M. R. & Stiefel, E. (1952) — Methods of Conjugate Gradients for Solving Linear Systems, J. Res. NBS](https://nvlpubs.nist.gov/nistpubs/jres/049/jresv49n6p409_A1b.pdf)
