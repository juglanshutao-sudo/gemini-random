# 特征选择算法跨数据机制对比实验室 (Mutual Info vs CV-Lasso vs Step-1 RFE vs Permutation KRR)

- **批次 / 槽位**: `20261230-g16v` / `P02`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

从零实现带 Miller-Madow 偏差修正的互信息筛选、内层 3 折交叉验证调参的坐标下降 L1 Lasso、标准单步剔除（step=1）Ridge RFE 与非线性 RBF 核岭回归置换重要性，在线性稀疏、强共线性（ρ=0.94）、非线性交互（XOR/sin）与低信噪比 4 类机制下联合评估支持集恢复 F1、双家族下游测试 R²（KRR 与 Linear Ridge）及单线程耗时。

## 核心机制

消除固定超参不公平性，为 Lasso 引入内层 3 折 CV 自动选择 λ，将 RFE 修正为标准 step=1 剔除，放开负 R² 坐标轴避免截断误导，并修复小样本 n<=40 时的验证集空切片退化。

## V2–V3 实测结果与验收结论

单线程 12 种子（n=260, d=40, k=5）实测：Linear Sparse 与 Low-SNR Noisy 下 CV-Lasso、Step-1 RFE 与 Perm Imp 均取得完美支持集恢复 F1=1.00（测试 R²=0.940 / 0.710）；Collinear (ρ=0.94) 下 CV-Lasso 保持 F1=1.00（R²=0.941）领先 Step-1 RFE（0.80）与边际置换 Perm Imp（0.60，受共线稀释）；Nonlinear (XOR/sin) 下 Perm Imp (KRR) 取得最高 F1=0.70（KRR R²=0.609），显著超越 Mutual Info（F1=0.60, R²=0.380）与线性方法 CV-Lasso/RFE（F1=0.40, R²=0.101）；耗时上 Step-1 RFE（1.47–1.67 ms）最快，CV-Lasso 共线场景达 40.12 ms。

## V2 独立对抗评审整改摘要

- 修复 P0 视觉截断缺陷：动态放开 Panel B 负 R² 下限并加入 y=0 基线，Panel C 改为对数耗时轴清晰呈现各方法 IQR 误差棒。
- 将 Lasso 升级为内层 3 折 CV 自适应 λ 与标准化，RFE 改为标准 step=1，互信息加入 Miller-Madow 有限样本偏差修正，并增补 Linear Ridge + RBF KRR 双家族下游评估器。
- 修复 select_permutation_krr 在小样本 n<=40 的空训练集切片缺陷及 select_rfe_ridge 的 k 边界校验，经 view_file 实图复验。

## 参考项目与文献

- https://academic.oup.com/jrsssb/article/58/1/267/7027929
- https://web.njit.edu/~usman/courses/cs732_spring15/GENESEL.PDF
- https://scikit-learn.org/stable/modules/generated/sklearn.feature_selection.mutual_info_regression.html
- https://scikit-learn.org/stable/modules/generated/sklearn.feature_selection.RFE.html
- https://scikit-learn.org/stable/modules/generated/sklearn.inspection.permutation_importance.html
