# 特征缩放（Raw / MinMax / Z-Score / Robust-IQR）对 k-NN 分类抗离群点 12 种子实证研究

- **项目 ID**：`feature-scale-minmax-zscore-robust-knn-lab--gem28c5--p12`
- **所属批次**：`20261230-gem-28c5`（槽位 `P12`）
- **类别**：`E` — 探索性多基线 12 种子科学实验研究
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

探索性 12 种子（2801–2812）严格仅在训练集拟合缩放器（零测试集泄露）的 k-NN 分类基准，对比异质尺度干净数据与离群点污染场景下 Raw、MinMax、Z-Score 与 Robust-IQR 的泛化准确率权衡。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **复现图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 3 名独立只读评审员代码与方法学审计。
- **V3**：3 名独立评审一致 PASS：零泄露验证通过。异质干净数据上 MinMax 95.42%（+46.77pp）、ZScore 95.31%（+46.66pp）远超 Raw 48.65%（H1 成立）；离群污染下 RobustIQR 95.31% 领先 MinMax 62.08% 达 +33.23pp（H2 成立）；干净场景 RobustIQR 95.00% 略低于 ZScore 95.31%（H3 否证），诚实结论：部分成立。

## 快速运行与复现

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## 权威参照（≥ 3 个）

- [scikit-learn — Compare the effect of different scalers on data with outliers](https://scikit-learn.org/stable/auto_examples/preprocessing/plot_all_scaling.html)
- [Cover, T. & Hart, P. (1967). Nearest neighbor pattern classification. IEEE Trans. Inf. Theory, 13(1), 21-27.](https://doi.org/10.1109/TIT.1967.1053964)
- [Hastie, T., Tibshirani, R., & Friedman, J. (2009). The Elements of Statistical Learning (2nd ed.).](https://hastie.su.domains/ElemStatLearn/)
