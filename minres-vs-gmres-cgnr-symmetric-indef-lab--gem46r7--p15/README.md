# MINRES vs GMRES、CGNR 与 Richardson 对称不定线性系统探索实验

- **项目编号**：`minres-vs-gmres-cgnr-symmetric-indef-lab--gem46r7--p15`（批次 `20261231-gem-46r7` · 槽位 `P15`）
- **分类**：D · 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **状态**：已完成（V0–V3，独立评审 3 份）
- **入口文件**：`experiment.py`
- **官方实验结论**：**`部分成立`**

## 项目概述

在精确 K=24 次矩阵向量乘同预算下，通过 12 种子对比真 O(1) 内存 Paige-Saunders MINRES、Full GMRES、CGNR 与预算诚实 Richardson 在对称不定系统上的相对残差（0/12 截断）。

## V3 独立评审修复记录

V3 升级为真 O(1) 内存渐进 Givens 旋转 Paige-Saunders MINRES（零基矩阵存储）、修复 GMRES 提前中断切片、移除 Richardson 谱范数预言机并消除 Krylov 精确平局的浮点伪 t 值；结论：部分成立（两场景均 2/3，与 Full GMRES 精确打平）。

## 权威参照（References）

- [C. C. Paige & M. A. Saunders, Solution of Sparse Indefinite Systems of Linear Equations (SIAM J. Numer. Anal., 1975)](https://epubs.siam.org/doi/10.1137/0712047)
- [Y. Saad & M. H. Schultz, GMRES: A Generalized Minimal Residual Algorithm (SIAM J. Sci. Stat. Comput., 1986)](https://epubs.siam.org/doi/10.1137/0907058)
- [Y. Saad, Iterative Methods for Sparse Linear Systems (2nd ed., SIAM, 2003)](https://www-users.cse.umn.edu/~saad/IterMethBook_2ndEd.pdf)
