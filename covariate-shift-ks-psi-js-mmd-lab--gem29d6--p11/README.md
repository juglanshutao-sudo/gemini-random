# 协变量漂移检测（KS / PSI / JS / RBF-MMD）均值与双峰形态 12 种子实证研究

- **项目 ID**：`covariate-shift-ks-psi-js-mmd-lab--gem29d6--p11`
- **所属批次**：`20261230-gem-29d6`（槽位 `P11`）
- **类别**：`E` — 探索性多基线 12 种子科学实验研究
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

探索性 12 种子（2901–2912）双样本协变量漂移检测基准，在统一 α=0.05 零假设校准阈值下对比 KS、PSI、JS 散度与无偏高斯 RBF-MMD² 在均值偏移与双峰形态偏移下的检出功效（Power）与耗时权衡。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **复现图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 3 名独立只读评审员代码与方法学审计。
- **V3**：3 名独立评审 PASS/MINOR 已修复分箱边界 `np.unique` 去重与图表误差棒文字间距并复验。均值偏移下 KS 85.21%、RBF-MMD 86.88%（H1 成立）；双峰形态偏移下 KS 已达 99.17%，MMD (99.79%)/JS (100.0%) 未领先 ≥10pp（H2 否证）；MMD 0.6812ms 慢于 KS 0.0400ms（H3 否证），诚实结论：部分成立。

## 快速运行与复现

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## 权威参照（≥ 3 个）

- [Gretton, A. et al. (2012). A Kernel Two-Sample Test. JMLR, 13, 723-773.](https://jmlr.org/papers/v13/gretton12a.html)
- [Massey, F. J. (1951). The Kolmogorov-Smirnov Test for Goodness of Fit. JASA, 46(253).](https://doi.org/10.1080/01621459.1951.10500769)
- [Lin, J. (1991). Divergence measures based on the Shannon entropy. IEEE Trans. Inf. Theory, 37(1).](https://doi.org/10.1109/18.61115)
