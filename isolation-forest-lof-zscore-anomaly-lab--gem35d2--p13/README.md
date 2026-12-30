# 多模态变密度与相关单峰高斯下的无监督异常检测（Z-Score/Mahalanobis/LOF/Isolation-Forest）探索实验室

- **项目编号**：`isolation-forest-lof-zscore-anomaly-lab--gem35d2--p13`
- **批次与槽位**：`20261231-gem-35d2` / `P13`（类别 D：探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审份数**：3
- **官方实验结论**：`有条件成立`

## 摘要

在 12 组固定种子（3501..3512）下使用精确 Mann-Whitney U AUROC 评测 4 种无监督异常检测器：多模态变密度局部异常场景下 LOF（0.9962±0.0038）显著优于 Isolation-Forest（0.8347±0.0249, t=23.2945, 12/12）与 Mahalanobis（0.5272±0.0651, t=24.0176, 12/12）；强相关单峰高斯离轴异常场景下 Mahalanobis（0.9983±0.0011）反超 Z-Score（t=22.7495, 12/12）、Isolation-Forest（t=20.0390, 12/12）与 LOF（t=3.4807, 11/12）。官方结论：有条件成立。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：3 名独立评审员全票判定 PASS，独立复算全部 5 项配对 t 检验（0 误差）并一致认可「有条件成立」的机制反转结论。
- **V3**：在 README 中明确标注 6.7% 污染率下的转导估计边界与超参范围，复验图表清晰无遮挡。

## 权威参照

- [Breunig, M. M. et al. (2000) — LOF: Identifying Density-Based Local Outliers, ACM SIGMOD](https://doi.org/10.1145/342009.335388)
- [Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008) — Isolation Forest, IEEE ICDM](https://doi.org/10.1109/ICDM.2008.17)
- [Mahalanobis, P. C. (1936) — On the generalised distance in statistics, PNISI](https://insa.nic.in/writereaddata/UpLoadedFiles/PINSA/Vol02_1936_1_Art05.pdf)
