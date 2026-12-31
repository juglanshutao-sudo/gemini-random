# 离散概率采样：Vose Alias Method vs Binary CDF / Linear / Rejection 探索实验

- **批次与槽位**：`20270101-gem-76y1` / `P11`
- **类别**：E（探索研发与统计基准实验）
- **状态**：已完成（V0–V3）
- **独立评审数**：3
- **官方实验结论**：`部分成立`

## 项目概述

12 种子可复现实验比较 Vose Alias Method 与 Binary CDF (bisect)、Linear Scan 及 Rejection Sampling 在 Zipf 分布（K=512, 100k draws）下的采样延迟与 TVD 精度。Vose Alias 显著快于 Linear (95.44×)、Rejection (123.93×) 与 Binary CDF (1.32×, t=5.87, df=11)，但未达到相对 C 实现 bisect 的 ≥1.5× 预设门槛，故诚实判为「部分成立」。

## 验证与复验结果

12 种子配对 t 检验（df=11, t_crit=2.201）全部复现；3 名独立评审（含图表视觉核查）通过并确认「部分成立」结论客观严谨。

## V3 独立评审修复记录

三名独立评审一致确认实验统计、失败判据与图表可读性无缺陷，V3 完成元数据、README 与目录同步。

## 权威参照（≥3）

- [Vose, M. D. (1991) A Linear Algorithm for Generating Random Numbers with a Given Distribution — IEEE TSE](https://ieeexplore.ieee.org/document/92917)
- [Walker, A. J. (1977) An Efficient Method for Generating Discrete Random Variables — ACM TOMS](https://dl.acm.org/doi/10.1145/355744.355749)
- [Keith Schwarz — Darts, Dice, and Coins: Sampling from a Discrete Distribution](https://www.keithschwarz.com/darts-dice-coins/)
