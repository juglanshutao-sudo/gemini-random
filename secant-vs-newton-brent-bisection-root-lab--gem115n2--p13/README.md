# Secant 割线法 vs Newton-Raphson / Brent / Bisection 标量求根 12 种子 180 题对照实验

- **项目编号**：`secant-vs-newton-brent-bisection-root-lab--gem115n2--p13`
- **所属批次**：`20270102-gem-115n2`（Slot `P13`）
- **类别**：D. 探索研发与对照基准实验室
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`experiment.py`
- **独立评审数**：3 名独立只读子智能体
- **官方实验结论**：`已否证`

## 项目摘要

12 种子 180 道光滑非线性单根测试题（TOL=1e-11，统一收敛判据与公平函数/导数计数）：四者收敛率均达 100.0%，但 Secant 平均评估次数（8.494±0.210）显著多于 Brent（7.739±0.225，t=21.503）与 Newton（7.844±0.223，t=10.131），仅显著优于 Bisection（38.422，t=-238.689）。「割线法以更少总评估击败 Brent/Newton」假设被严格否证，官方结论：已否证。

## 复现与验证

```bash
python3 experiment.py
```

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 3 名独立只读子智能体评审。
- **V3**：综合 3 名独立评审（A/B/C）意见：在 solve_brent 逆二次插值中补齐 fa!=fb 除零守卫、在 solve_newton 中先判断 |f(x)|<TOL 再计算 df(x) 消除不公平冗余导数计数、统一收敛判据，并修复 benchmark_plot.png 左侧 y 轴上限与标签防碰撞；重跑后客观记录假设「已否证」。

## 权威参照（≥3）

- [Brent, R. P. (1973) — Algorithms for Minimization without Derivatives, Prentice-Hall](https://maths-people.anu.edu.au/~brent/pub/pub011.html)
- [Traub, J. F. (1964) — Iterative Methods for the Solution of Equations (Secant efficiency index φ≈1.618)](https://en.wikipedia.org/wiki/Secant_method)
- [Press, W. H. et al. (2007) — Numerical Recipes (3rd ed.), Chapter 9: Root Finding](https://numerical.recipes/)
