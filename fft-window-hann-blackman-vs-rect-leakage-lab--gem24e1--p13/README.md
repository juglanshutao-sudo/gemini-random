# FFT 窗函数泄漏与主瓣分辨率权衡 12 种子实证实验室

- **项目 ID**：`fft-window-hann-blackman-vs-rect-leakage-lab--gem24e1--p13`
- **批次**：`20261230-gem-24e1`（槽位 `P13`）
- **类别**：E · 探索研发与算法实证实验
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3） · 独立评审数：3

## 项目概述

在 N=512、12 随机相位种子下对比周期型 Rectangular、Hann、Hamming 与 4 项 Blackman-Harris 窗。Blackman-Harris 在 -55 dB 弱音检测中相对矩形窗获得 +43.35 dB 局部 SNR 增益（H1 成立），但因宽主瓣无法分辨 1.5-bin 邻近双音（谷深 0.48 dB < 3 dB，而矩形窗达 7.48 dB，H2 未成立）；官方结论：部分成立。

## 官方研究结论

- **结论标签**：`部分成立`（经 3 名独立评审审计，12 种子确定性复现）
- **图表与数据**：参见同目录 `results.json` 与 `benchmark_plot.png`

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 3 名独立只读评审审计。
- **V3**：将对称窗（N-1）改为频谱分析标准周期窗（DFT-even，分母 N），修复 Task B 峰谷切片重叠问题（要求严格内部极小值），并修正噪声底注释。

## 权威参考资料

- [F. J. Harris (1978) — On the Use of Windows for Harmonic Analysis with the DFT (Proc. IEEE)](https://ieeexplore.ieee.org/document/1455106)
- [A. H. Nuttall (1981) — Some Windows with Very Good Sidelobe Behavior (IEEE TASSP)](https://ieeexplore.ieee.org/document/1163506)
- [SciPy Signal Processing — Window Functions Documentation](https://docs.scipy.org/doc/scipy/reference/signal.windows.html)
