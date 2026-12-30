# AMSGrad vs Adam、RMSProp 与动量 SGD 周期尖峰梯度探索实验

- **项目编号**：`amsgrad-vs-adam-rmsprop-sgd-nonconvex-lab--gem48t9--p15`（Batch 48 / `20261231-gem-48t9` / `P15`）
- **类别**：D. 探索性科学计算与算法假设检验
- **入口文件**：`experiment.py`
- **探索研发**：是 | **真实需求证据**：否 | **独立评审数**：3
- **官方实验结论**：`部分成立`

## 项目简介

12 种子等步数（T=1200）且独立验证集调优学习率的优化器对照实验：Reddi 周期尖峰平均遗憾中 AMSGrad（-0.91）显著优于 Adam（-0.79）与偏置校正 RMSProp（-0.66），但弱于调优动量 SGD（-1.01）；真非凸余弦势垒中 AMSGrad（-5.76）显著胜过全部 3 项基线。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 3 名独立只读评审员审计。
- **V3**：采纳 3 名独立评审关键修复：将 Regime B 替换为真非凸余弦势垒（f'' 下探至 -2.2w_i<0）、采用独立种子 4800 公平网格调优学习率、为 RMSProp 补充偏置校正、Regime A 改用 Reddi 平均期望遗憾实现 0/12 截断，官方结论由 V1 成立修订为部分成立。

## 真实权威参照

- [Reddi, Kale & Kumar, On the Convergence of Adam and Beyond (ICLR 2018)](https://openreview.net/forum?id=ryQu7f-RZ)
- [Kingma & Ba, Adam: A Method for Stochastic Optimization (ICLR 2015)](https://arxiv.org/abs/1412.6980)
- [Choi et al., On Empirical Comparisons of Optimizers for Deep Learning (2019)](https://arxiv.org/abs/1910.05446)
