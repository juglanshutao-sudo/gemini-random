# 固定预算黑盒超参数优化（Grid / Random / Successive Halving / TPE）12 种子实证研究

- **项目编号**: `hyperopt-grid-random-halving-tpe-lab--gem30e7--p13`
- **所属批次**: `20261230-gem-30e7` (`P13`)
- **类别**: `E` — 探索性多基线 12 种子科学实验研究
- **入口文件**: `experiment.py`
- **探索研发项目**: `是 (3 名独立评审)`
- **真实需求证据**: `否`
- **官方实验结论**: `有条件成立`

## 简介

探索性 12 种子（3001–3012）黑盒超参数优化对比研究，在严格对齐 B=36 等效全保真评估预算下，对比网格搜索（3×3×2×2）、随机搜索、多保真连续减半（Successive Halving）与 1D Parzen-TPE-Lite 在低有效维度与 4D 耦合多峰目标上的寻优表现。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 3 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 3 名独立评审指出 V1 中 TPE _kde1d 缺失 1/(bw√2π) 归一化因子且未混入均匀探索候选：V3 已补全归一化因子与 20% 均匀探索并更新结论说明。复验结果：低有效维下 Random（0.207）与 TPE（0.335）均大幅击败 Grid（1.232），而多保真 Successive Halving 在两制度下均夺冠（0.059 / 1.667），诚实结论：有条件成立。

## 权威参考资料

- [Bergstra, J. & Bengio, Y. (2012). Random Search for Hyper-Parameter Optimization. JMLR, 13, 281-305.](https://jmlr.org/papers/v13/bergstra12a.html)
- [Bergstra, J. et al. (2011). Algorithms for Hyper-Parameter Optimization (TPE). NeurIPS 24.](https://papers.nips.cc/paper/2011/hash/86e8f7ab32cfd12577bc2619bc635690-Abstract.html)
- [Jamieson, K. & Talwalkar, A. (2016). Non-stochastic Best Arm Identification and Hyperparameter Optimization. AISTATS.](https://proceedings.mlr.press/v51/jamieson16.html)
