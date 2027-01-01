# Andrew 单调链 vs Graham 扫描 vs Jarvis 步进二维凸包探索评测

- **项目编号**：`graham-scan-vs-jarvis-march-monotone-hull-lab--gem84g9--p12`
- **所属批次**：`20270101-gem-84g9`（槽位 `P12`，类别 `D`）
- **探索研发**：是 | **真实需求证据**：否 | **独立评审数**：3
- **官方实验结论**：`有条件成立`
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`

## 简介

12 种子（均匀正方形 n=2500 h≈19.7、高斯点云 n=2500 h≈11.7、圆周边界 n=500 h=500，预热+3次重复+随机顺序，0 顶点偏差）二维凸包多基线对照实验，官方结论「有条件成立」：Andrew 单调链在均匀分布（1.62 vs 1.80 ms, t=35.80）与高斯分布（1.63 vs 1.74 ms, t=22.36）显著快于含 atan2 的 Graham 扫描，且在圆周退化情形碾压 O(nh) 的 Jarvis 步进（0.254 vs 26.90 ms, t=193.14）；但在小规模圆周上单调链与 Graham 统计持平（t=1.71），且 CPython 下 Jarvis 在高斯点云（3.37 ms）未能超越调用 C 层排序的单调链（1.63 ms）。

## 运行与验证

运行 `python3 experiment.py` 复现 12 种子统计、`results.json` 与 `benchmark_plot.png`。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 3 名独立评审审查并形成结构化缺陷清单。
- **V3**：三名独立评审（Reviewer-A/B/C）中 Reviewer-C 建议增加预热、多次重复、随机执行顺序、共线/重复点边界断言及在 `results.json` 显式记录 `n_points` → V3 全部落实并重跑，在圆周小样本下诚实记录 Graham 与单调链统计持平（t=1.71），结论更新为「有条件成立」。

## 参考资料

- [Andrew (1979) — Another Efficient Algorithm for Convex Hulls in Two Dimensions (IPL)](https://doi.org/10.1016/0020-0190(79)90072-3)
- [Graham (1972) — An Efficient Algorithm for Determining the Convex Hull of a Finite Planar Set (IPL)](https://doi.org/10.1016/0020-0190(72)90045-2)
- [Jarvis (1973) — On the Identification of the Convex Hull of a Finite Set of Points in the Plane (IPL)](https://doi.org/10.1016/0020-0190(73)90020-3)
