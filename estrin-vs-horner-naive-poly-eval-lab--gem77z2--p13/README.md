# 多项式求值：Estrin 并行树方案 vs Horner 法 / 朴素幂次求值探索实验

- **项目 ID**：`estrin-vs-horner-naive-poly-eval-lab--gem77z2--p13`
- **所属批次**：`20270101-gem-77z2`（槽位 `P13`）
- **类别**：`E` — 探索研发与统计基准实验
- **属性标签**：探索研发（官方结论：已否证）
- **当前阶段**：`V3`（已完成，独立评审数：3）

## 项目简介

12 种子（7701–7712，d=15/63/255，数值误差 ≤8.88e-16）检验 Estrin 树形求值在单线程标量 CPython 中能否加速高次多项式求值。实测 Estrin 较 Horner 慢 2.95–3.20×（d=255: 5.007ms vs 1.566ms, t=+108.37），因每层归约列表分配与索引开销远超依赖链缩短收益，严格按失败判据诚实判为「已否证」。

## 探索实验结论与图表

- **官方结论标签**：`已否证`
- **实验配置**：12 独立随机种子（7701–7712），配对 t 检验（df=11，t_crit=2.201），原始结果保存在 `results.json`，可视化图表保存在 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：三名独立评审一致确认数值精度、12 种子统计显著性与诚实否证结论严谨可靠，完成 V3 归档。

## 权威参照（≥ 3）

- [Estrin, G. (1960) Organization of Computer Systems — The Fixed Plus Variable Structure Computer — Proc. WJCC](https://dl.acm.org/doi/10.1145/1460361.1460365)
- [Knuth, D. E. — The Art of Computer Programming Vol. 2 §4.6.4 (Evaluation of Polynomials)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Muller, J.-M. — Elementary Functions: Algorithms and Implementation (Estrin vs Horner ILP)](https://link.springer.com/book/10.1007/978-1-4899-7983-4)
