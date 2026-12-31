# CORDIC-16 vs Taylor-7 / Padé-[3/2] / Linear-LUT-256 三角函数逼近 12 种子多区间探索实验

- **项目编号**：`cordic-vs-taylor-pade-lut-trig-lab--gem65m8--p12`
- **所属批次**：`20261231-gem-65m8`（槽位 `P12`）
- **类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审数**：3
- **官方实验结论**：`已否证`

## 项目简介

在 12 组随机种子（201..212）下对比无乘法 16 次迭代 CORDIC 与 Taylor-7、Padé-[3/2] 及 256 项线性插值查找表在低角度 [0, π/8]、全象限 [0, π/2] 与高角度 [3π/8, π/2] 下的 MAE。实测全局占优假设被否证：高角度区间 CORDIC-16（2.95e-6）优于 Linear-LUT-256（3.06e-6）及多项式基线，但低角度区间 Taylor-7（6.13e-11）、Padé-[3/2]（3.90e-8）与 LUT-256（6.09e-7）误差低 1–5 个数量级，全象限由 LUT-256（2.00e-6）胜出。官方结论：已否证。

## 实测验证结果

12 种子（201..212）；Low-Angle: Taylor-7=6.13e-11 胜出（CORDIC-16=1.48e-5）；Full Quadrant: LUT-256=2.00e-6 胜出；High-Angle: CORDIC-16=2.95e-6 胜出。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全覆盖审核：评审员 A/B/C 均评 PASS（确认图表清晰、统计检验严谨、已否证结论诚实），同时建议对 sin_lut256 下界增加 max(0, ...) 夹紧、beats_high_poly 补充 significant_005 判定并精修结论文字量级描述。
- **V3**：已采纳全部改进建议（sin_lut256 下界夹紧、beats_high_poly 补齐显著性判断、修正结论描述为“低 1–5 个数量级”），重跑 12 种子完全复现。官方结论保持“已否证”。

## 参考资料

- [Volder, J. E. (1959) — The CORDIC Trigonometric Computing Technique, IRE Trans. Electronic Computers EC-8(3), 330–334](https://doi.org/10.1109/TEC.1959.5222693)
- [Muller, J.-M. (2016) — Elementary Functions: Algorithms and Implementation, 3rd Ed., Birkhäuser](https://doi.org/10.1007/978-1-4899-7983-4)
- [Baker, G. A. & Graves-Morris, P. (1996) — Padé Approximants, 2nd Ed., Cambridge University Press](https://doi.org/10.1017/CBO9780511530074)
