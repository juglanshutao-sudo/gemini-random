# 自回归谱估计（Burg vs Yule-Walker vs FFT/Welch）12 种子对照实验室

- **项目编号**：`levinson-durbin-burg-yule-ar-spec-lab--gem40j7--p11`
- **批次 / 槽位**：`20261231-gem-40j7` / `P11`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人次**：3
- **官方结论**：`部分成立`

## 项目简介

在短时双正弦含噪信号（N=64, 12 种子 4001..4012）上对比 Burg AR(12)、Yule-Walker Levinson-Durbin、Hann 周期图与 Welch PSD。SNR=12dB 下 Burg 分辨率 83.3%（MAE=0.01518），显著优于受瑞利极限约束的 Welch（0.0%, t=-5.33），但对 Yule-Walker（t=-2.19）与 Hann FFT（t=-1.22）未达 t_crit=2.201；SNR=6dB 下高阶 AR 出现噪声伪峰反被 Hann FFT 超越（t=+2.34）。官方结论：部分成立。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 3 名独立只读评审员深度审查。
- **V3**：3 名独立评审一致确认 Burg/YW 反射系数稳定性与『部分成立』结论诚实无误；V3 按评审建议补充中位数 MAE 与 IQR 指标以揭示双峰漏检偏态，并明确标注 Welch(L=32) 为瑞利极限负对照，全量复验通过。

## 权威参照

- [Burg, J. P. (1975) — Maximum Entropy Spectral Analysis, Stanford PhD Dissertation](https://sepwww.stanford.edu/data/media/public/theses/sep06.pdf)
- [Kay, S. M. (1988) — Modern Spectral Estimation: Theory and Application](https://dl.acm.org/doi/book/10.5555/42725)
- [Stoica, P. & Moses, R. (2005) — Spectral Analysis of Signals](https://www.pearson.com/en-us/subject-catalog/p/spectral-analysis-of-signals/P200000003198)
