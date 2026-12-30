# 探索研发：稀疏对称正定方程组 Jacobi vs Gauss-Seidel vs SOR vs Conjugate Gradient 收敛基准实验室

- **项目 ID**：`linear-solve-cg-vs-jacobi-sor-lab--gem19f3--p12`
- **所属批次**：`20261230-gem-19f3`（槽位 `P12`）
- **类别**：`E` — 探索性算法与基准研究
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`3`
- **探索研发官方结论**：**`有条件成立`**

## 项目简介

12 种子可复现数值线性代数实验，在 2D Poisson 五点差分 SPD 网格（16×16 与 32×32）上对比 Jacobi、红黑 Gauss-Seidel、理论最优松弛因子 SOR 与共轭梯度法 (CG) 收敛至 1e-8 残差的迭代数与耗时。

## 使用与验证

运行 `python3 spd_solver_lab.py --self-test` 校验 4 求解器一致性，运行 `python3 spd_solver_lab.py` 复现 12 种子收敛基准。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审完成复核：评审 #3 独立构造 256×256 矩阵验证 SPD（对称误差 0，κ=116.46）且 CG 真实残差与递归残差一致至 5.02e-9；H1（16×16）CG 迭代仅占 Jacobi 的 5.7%、加速 11.71× 全通过；H2（32×32）SOR 占比 3.32%、CG 占比 3.1%、最大残差 9.97e-9 全通过，仅 CG 平均迭代 100.9 次微幅超出预注册绝对上限 100（+0.9 次）。评审 #1 建议严格定为「有条件成立」，评审 #2/#3 建议「成立」并指出零右端项 b=0 除零边界。
- **V3**：补齐全部求解器的零右端项 bnorm==0 守卫并复验自测；遵循严格科学口径（不事后修改 100 迭代上限），官方结论定为「有条件成立」（所有相对收敛比与 1e-8 残差均大幅达标，仅 32×32 随机右端项 CG 均值 100.9 略高于 100）。

## 权威参照（≥3）

- [Hestenes & Stiefel (1952) — Methods of Conjugate Gradients for Solving Linear Systems (J. Res. NBS)](https://nvlpubs.nist.gov/nistpubs/jres/049/jresv49n6p409_A1b.pdf)
- [Yousef Saad (2003) — Iterative Methods for Sparse Linear Systems (2nd ed., SIAM)](https://www-users.cse.umn.edu/~saad/IterMethBook_2ndEd.pdf)
- [J. R. Shewchuk (1994) — An Introduction to the Conjugate Gradient Method Without the Agonizing Pain](https://www.cs.cmu.edu/~quake-papers/painless-conjugate-gradient.pdf)
