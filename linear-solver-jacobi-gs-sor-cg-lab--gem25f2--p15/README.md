# 探索实验：二维泊松方程迭代求解器 Jacobi vs GS vs 最优 SOR vs CG (`linear-solver-jacobi-gs-sor-cg-lab--gem25f2--p15`)

- **批次**：`20261230-gem-25f2`（槽位 `P15`）
- **类别**：`E` — 探索研发与实证基准实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方结论**：`部分成立`

## 简介
12 种子在 24×24 二维 SPD 泊松方程（576 未知数，相对残差 <1e-6）上采用零拷贝步进切片公平对比 4 种求解器；CG 较 Jacobi 迭代减少 27.37× 且墙钟时间最快（较最优 SOR 快 2.5×），但面对理论最优松弛因子 SOR(ω*=1.777) 时迭代优势为 1.22×（未达 2× 预设阈值）。官方结论：部分成立。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 3 名独立子智能体只读代码与方法学审查。
- **V3**：修复 V2 评审 #2/#3 指出的 MAJOR 公平性缺陷：将 RB-GS/SOR 改写为零拷贝步进切片、引入理论最优 ω*=1.7772 并统一每步残差检查；复验后 H2（CG 相对最优 SOR 迭代 <1/2）被诚实证伪，结论由「成立」更新为「部分成立」。

## 参考资料
- [Hestenes & Stiefel (1952), Methods of Conjugate Gradients for Solving Linear Systems, J. Res. NBS](https://nvlpubs.nist.gov/nistpubs/jres/049/jresv49n6p409_A1b.pdf)
- [Saad (2003), Iterative Methods for Sparse Linear Systems (2nd ed., SIAM)](https://www-users.cse.umn.edu/~saad/IterMethBook_2ndEd.pdf)
- [Shewchuk (1994), An Introduction to the Conjugate Gradient Method Without the Agonizing Pain](https://www.cs.cmu.edu/~quake-papers/painless-conjugate-gradient.pdf)
