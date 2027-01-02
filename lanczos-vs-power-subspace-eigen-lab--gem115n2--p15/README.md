# Lanczos 双遍再正交化三对角化 vs 幂法 / 子空间迭代 / 瑞利商迭代 12 种子对照实验

- **项目编号**：`lanczos-vs-power-subspace-eigen-lab--gem115n2--p15`
- **所属批次**：`20270102-gem-115n2`（Slot `P15`）
- **类别**：D. 探索研发与对照基准实验室
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`experiment.py`
- **独立评审数**：3 名独立只读子智能体
- **官方实验结论**：`有条件成立`

## 项目摘要

12 种子（n=80 谱聚集 SPD 矩阵，gap∈[0.03,0.07]，残差<1e-8）：带双遍 CGS2 再正交化的 Lanczos 以 40.0±1.48 次矩阵向量乘（2.575±0.288 ms）实现 12/12 命中 λ_max，显著优于 Power（600.0 次，0/12 命中，t=-1313.316）与 Subspace4（540.0 次，12/12 命中，3.709 ms，t=-47.542）；RQI_Warm 虽算次更少（24.5 次，0.339 ms）但仅 2/12 命中 λ_max（10/12 误收敛至次大特征值）。官方结论：有条件成立。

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
- **V3**：综合 3 名独立评审（A/B/C）意见：将 run_lanczos 修正为真正双遍 CGS2 再正交化、在 run_rqi_warm 计入线性求解操作、在 results.json 补齐 time_ms_sd 与配对差值 sd_d、采用命中率约束的可靠判定逻辑，并在 benchmark_plot.png 右图补齐 ±1 SD 误差棒、标注 (hits/12) 及拉高 y 轴彻底消除碰撞。

## 权威参照（≥3）

- [Lanczos, C. (1950) — An iteration method for the solution of the eigenvalue problem of linear differential and integral operators, J. Res. Natl. Bur. Stand. 45: 255–282](https://doi.org/10.6028/jres.045.026)
- [Golub, G. H. & Van Loan, C. F. (2013) — Matrix Computations (4th ed.), Chapter 10: Large Sparse Eigenvalue Problems](https://jhupbooks.press.jhu.edu/title/matrix-computations)
- [Parlett, B. N. (1998) — The Symmetric Eigenvalue Problem, SIAM Classics in Applied Mathematics](https://doi.org/10.1137/1.9781611971163)
