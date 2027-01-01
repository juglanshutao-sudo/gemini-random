# Brent 混合求根算法 vs 二分法 / 割线法 / 牛顿法 12 种子收敛效率与稳健性探索实验

- **项目编号**: `brent-root-vs-bisection-secant-newton-lab--gem105c2--p11`
- **批次**: `20270102-gem-105c2`（槽位 `P11`）
- **分类**: D · 探索研发与对照实验
- **入口文件**: `experiment.py`
- **当前阶段**: V3（已完成，独立评审 3 名）

## 项目简介

12 种子（每批 30 题、共 360 题，覆盖光滑指数、陡峭 tanh 与平缓拐点三次函数）对照实验：Brent 保持 100.0% 区间内收敛率，显著高于割线法（69.2%，111 次失败）与牛顿法（78.3%，78 次失败）；在剥离早停失败偏差后的仅收敛均值上，Brent 仅需 12.28 次函数求值，较二分法（40.6 次）减少 69.77%（配对 t = 232.83, df=11）。官方结论：成立。

## 探索实验官方结论

- 官方结论标签：**成立**
- 独立评审数量：**3 名**（Reviewer-A / Reviewer-B / Reviewer-C）
- 实验结果图表：`benchmark_plot.png` 与 `results.json`

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 3 名独立评审（A/B/C）一致指出早停失败偏差：割线法（111/360 失败）与牛顿法（78/360 失败）溢出早停拉低总体均值；建议分离仅收敛均值、为 brent() 增设异号断言并在 results.json 注明牛顿法每步计 2 次求值（f+df）。
4. **V3**: 补齐 brent()/bisection() 端点异号守卫，分离 mean_evals_converged 与 failed_runs_out_of_360，明确标注牛顿法求值口径并重绘带失败标注的 benchmark_plot.png，视觉复核清晰无重叠。

## 权威参照（≥ 3 项）

- [Brent, R. P. (1973) — Algorithms for Minimization without Derivatives (Chapter 4)](https://maths-people.anu.edu.au/~brent/pub/pub011.html)
- [SciPy Reference — scipy.optimize.brentq](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.brentq.html)
- [Press, W. H. et al. — Numerical Recipes (Section 9.3: Van Wijngaarden–Dekker–Brent Method)](https://numerical.recipes/)
