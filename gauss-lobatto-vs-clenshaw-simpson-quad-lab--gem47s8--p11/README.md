# Gauss-Lobatto 求积 vs Clenshaw-Curtis、Simpson 与梯形法探索实验

- **项目编号**：`gauss-lobatto-vs-clenshaw-simpson-quad-lab--gem47s8--p11`（Batch `20261231-gem-47s8` · P11）
- **类别**：D — 探索性数值算法对比研发（多基线+12种子+配对t检验）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立子智能体只读评审（V2 → V3 闭环修复）
- **官方实验结论**：`有条件成立`

## 项目简介

在等节点预算 N=11（12 种子，0/12 截断）下，于光滑解析振荡函数与非光滑折点函数 |x-c| 两个体制对比 Gauss-Lobatto 与 Clenshaw-Curtis、Composite Simpson、梯形法。

## V3 迭代与评审修复

三名独立评审一致 PASS：光滑解析体制 GL (-8.07) 显著击败全部三基线 (t<=-14.03)，非光滑折点体制退化为无显著优势 (-2.37 vs -2.30/-2.50/-2.22)；官方结论：有条件成立。

## 权威参照

- [L. N. Trefethen, Is Gauss Quadrature Better than Clenshaw-Curtis? (SIAM Review, 2008)](https://epubs.siam.org/doi/10.1137/060659831)
- [Wolfram MathWorld: Lobatto Quadrature](https://mathworld.wolfram.com/LobattoQuadrature.html)
- [NIST DLMF §3.5: Quadrature](https://dlmf.nist.gov/3.5)
