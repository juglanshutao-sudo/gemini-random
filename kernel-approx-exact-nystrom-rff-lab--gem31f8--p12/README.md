# RBF 核矩阵近似多基线探索实验（Nystrom-Uniform / Nystrom-KMeans / RFF / ORF）

- **项目编号**：`kernel-approx-exact-nystrom-rff-lab--gem31f8--p12`（Batch `20261230-gem-31f8` / `P12`）
- **类别**：`E` — 探索性科学研究与多基线对照实验
- **状态**：`已完成 (V3)` | **入口**：`experiment.py`
- **独立评审**：3 名只读独立子智能体评审
- **官方实验结论**：`有条件成立`

## 简介
在 n=300, d=10, m=40 预算下跨 12 固定种子对比 Nystrom-Uniform、Nystrom-KMeans、RFF 与 ORF。Nystrom-KMeans 在平滑低维流形 (0.0011) 与多尺度聚类 (0.0048) 上均以 12/12 胜率显著优于全部基线 (t=-5.691 / -10.918)；但 ORF 相对 RFF 的误差降幅在 12 种子上未达统计显著 (t=-0.764 / -1.387)，V3 严格收紧结论为「有条件成立」。

## 真实验证记录
- `12 seeds 3101..3112; Nystrom-KMeans 12/12 wins (t=-5.69/-10.92), ORF vs RFF n.s. (t=-0.76/-1.39); Verdict=有条件成立`

## V0–V3 迭代日志
- V0: 设定平滑流形与多尺度聚类双场景、m=40 固定秩预算与双项联合假设。
- V1: 实现 Exact RBF、K-Means++ Nystrom、RFF 与 Haar-QR+Chi 缩放 ORF，运行 12 种子基准并绘制图表。
- V2: 3 名独立评审员一致指出 ORF vs RFF 均值差距在 n=12 下不显著（t=-0.76/-1.12），原「成立」结论过宽，建议增加耗时统计。
- V3: 引入配对 t 检验门槛与毫秒耗时记录，诚实将官方结论从「成立」收紧为「有条件成立」并复检更新图表。

## 权威参照
- C. K. I. Williams & M. Seeger, Using the Nyström Method to Speed Up Kernel Machines, NeurIPS (2000)
- A. Rahimi & B. Recht, Random Features for Large-Scale Kernel Machines, NeurIPS (2007)
- F. X. Yu et al., Orthogonal Random Features, NeurIPS (2016)
