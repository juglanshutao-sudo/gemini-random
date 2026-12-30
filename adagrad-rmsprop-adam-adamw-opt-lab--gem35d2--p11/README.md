# 各向异性稀疏梯度与各向同性噪声下自适应一阶优化器（SGD-M/AdaGrad/RMSProp/Adam/AdamW）探索实验室

- **项目编号**：`adagrad-rmsprop-adam-adamw-opt-lab--gem35d2--p11`
- **批次与槽位**：`20261231-gem-35d2` / `P11`（类别 D：探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审份数**：3
- **官方实验结论**：`部分成立`

## 摘要

在 12 组固定种子（3501..3512）共享噪声/掩码配对设计下对比 5 种一阶优化器：各向异性稀疏梯度场景中 Adam（-1.3305±0.7120）显著优于 SGD-Momentum（-0.3384±0.6132, t=-3.1611, 10/12），与 AdaGrad 差异不显著（t=-0.6004）；但在 L2 正则化二次目标上，解耦衰减的 AdamW 显著劣于耦合 L2 的 Adam（两场景 t=+5.7292 与 +7.9773），且各向同性场景中 AdaGrad 最优（-1.5799±0.2356）。官方结论：部分成立。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：3 名独立评审员一致核验全部 12 种子统计量（0 误差）并认可「部分成立」结论，同时指出 AdamW 与耦合 L2 二次目标驻点不同，并建议补充 iso_adam_vs_adagrad 配对检验。
- **V3**：补齐 iso_adam_vs_adagrad 配对 t 检验（+0.4016, t=+9.3154, 0/12），重跑 12 种子并完成图表视觉复核。

## 权威参照

- [Kingma, D. P. & Ba, J. (2015) — Adam: A Method for Stochastic Optimization, ICLR](https://arxiv.org/abs/1412.6980)
- [Loshchilov, I. & Hutter, F. (2019) — Decoupled Weight Decay Regularization (AdamW), ICLR](https://arxiv.org/abs/1711.05101)
- [Duchi, J., Hazan, E., & Singer, Y. (2011) — Adaptive Subgradient Methods (AdaGrad), JMLR](https://jmlr.org/papers/v12/duchi11a.html)
