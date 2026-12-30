# 1D 信号反卷积（Richardson-Lucy vs 裁剪/未裁剪 Wiener & Tikhonov）12 种子对照实验室

- **项目 ID**：`richardson-lucy-wiener-tikhonov-deconv-lab--gem41k8--p11`
- **批次**：`20261231-gem-41k8`（槽位 `P11`）
- **分类**：D — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方结论**：`成立`

## 简介

在异方差高斯近似泊松-高斯噪声（12 种子 4101..4112）下对比 Richardson-Lucy(40 iter)、非负裁剪 Wiener/Tikhonov、原始 Wiener/Tikhonov 与直接 FFT 逆滤波。高低信噪比下 RL（RMSE=0.0406/0.0800，0% 负值振铃）均显著优于全部 5 项基线（对裁剪 Wiener t=-8.47/-7.76，对裁剪 Tikhonov t=-8.91/-6.09）。官方结论：成立。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `experiment.py` 核心实现与自动化测试/基准实验。
- **V2**：完成 3 名独立只读评审员代码/安全/统计审计。
- **V3**：3 名独立评审指出原线性基线未做非负裁剪可能混杂对比（MAJOR/MINOR）；V3 新增 Wiener_Clipped 与 Tikhonov_Clipped 基线、对齐 eps=1e-3 并澄清异方差高斯近似模型。复验显示 RL 仍以 t=-8.47/-8.91（高 SNR）与 t=-7.76/-6.09（低 SNR）显著胜出，『成立』结论稳健。

## 权威参照

- [Richardson, W. H. (1972) — Bayesian-Based Iterative Method of Image Restoration, JOSA 62(1)](https://opg.optica.org/josa/abstract.cfm?uri=josa-62-1-55)
- [Lucy, L. B. (1974) — An iterative technique for the rectification of observed distributions, AJ 79](https://ui.adsabs.harvard.edu/abs/1974AJ.....79..745L)
- [Hansen, P. C. (2010) — Discrete Inverse Problems: Insight and Algorithms, SIAM](https://epubs.siam.org/doi/book/10.1137/1.9780898718836)
