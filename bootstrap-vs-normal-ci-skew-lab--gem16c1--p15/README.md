# 探索研发：偏态小样本 95% 置信区间覆盖率 Bootstrap-t vs BCa vs Percentile vs Normal-t 实验室 (`bootstrap-vs-normal-ci-skew-lab--gem16c1--p15`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P15` · **类别**：`E（探索性算法与基准研究）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`3`
- **入口文件**：`ci_coverage_skew_lab.py`

## 简介

12 种子 × 300 次试验（共 3,600 次独立模拟）对比 Studentized Bootstrap-t、BCa、Percentile 与传统 Normal-t 区间在重偏 Lognormal(0,1) 与中偏 Exponential(1) 下的实际覆盖率。

## 探索实验结论（官方标签：部分成立）

![Benchmark Plot](benchmark_plot.png)

```json
{
  "h1_lognorm_normal_t_cov_pct": 86.03,
  "h1_lognorm_boot_t_cov_pct": 91.08,
  "h1_boot_t_gain_vs_normal_pp": 5.05,
  "h2_exp_percentile_cov_pct": 90.36,
  "h2_exp_bca_cov_pct": 90.81,
  "h2_exp_boot_t_cov_pct": 93.94
}
```

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：3 名独立评审确认公式严谨：H2 完全达标（Bootstrap-t 93.94% ∈ [92.5%,97.5%]），但 H1 中 Lognormal(0,1) n=20 下 Bootstrap-t 实测 91.08% 较预注册 ≥92% 差 0.92 pp；另建议增大 B 并加空数组兜底（MINOR）。
- **V3 修复与复验**：将重抽样次数提升至 B=800 并补全退化样本兜底保护，不改预注册阈值，诚实定性为“部分成立”。

## 权威参照

- [Efron & Tibshirani (1993) — An Introduction to the Bootstrap (Chapman & Hall/CRC)](https://www.routledge.com/An-Introduction-to-the-Bootstrap/Efron-Tibshirani/p/book/9780412042317)
- [Bradley Efron (1987) — Better Bootstrap Confidence Intervals (JASA)](https://www.tandfonline.com/doi/abs/10.1080/01621459.1987.10478410)
- [Tim Hesterberg (2015) — What Teachers Should Know About the Bootstrap (The American Statistician)](https://arxiv.org/abs/1411.5279)
