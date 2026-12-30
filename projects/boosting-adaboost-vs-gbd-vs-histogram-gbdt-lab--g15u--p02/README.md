# 梯度提升与集成学习算法对比实验室 (AdaBoost vs Exact GBDT vs Histogram GBDT vs Bagged Trees)

- **批次 / 槽位**: `20261230-g15u` / `P02`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

从零实现离散 AdaBoost 决策桩、精确排序分裂 GBDT、分箱直方图 Histogram GBDT 与同容量 Bagged Trees，在 XOR 交互、15% 标签噪声、10:1 类别不平衡与 24 维高维稀疏 4 类数据机制下对比 ROC-AUC、PR-AUC、Log-Loss 与单线程训练耗时。

## 核心机制

采用统一树深与树数配额（45 棵树, max_depth=2, 12 种子乱序执行），修正 Histogram GBDT 分箱边界 side='left' 使训练与推理严格等价，并为 AdaBoost 退化常量特征加入 best_err>=0.5 早停防负权重。

## V2–V3 实测结果与验收结论

单线程 12 种子同容量（45 棵树, d=2）实测：XOR 交互机制下 depth-2 集成（GBDT AUC=0.8666 / HistGBDT=0.8753 / Bagged=0.8881）显著超越深度受限的 AdaBoost 决策桩（0.6625, Log-Loss=0.6725）；15% 标签噪声下两类 GBDT（AUC=0.9867–0.9875, Log-Loss=0.2882–0.2914）稳健领先 AdaBoost（0.9488, 0.3449）；24 维高维稀疏机制下 Histogram GBDT（71.41ms）比 Exact GBDT（100.62ms）提速 1.41x 且保持近乎一致的 AUC（0.8570 vs 0.8600）与更高 PR-AUC（0.8647 vs 0.8596）。

## V2 独立对抗评审整改摘要

- 修复独立评审发现的 CRITICAL 缺陷：HistogramGBDTClassifier 训练期 side='right' (< edges) 与推理期 <= thresh 边界不一致导致的离散特征 22.5% 误路由，统一改为 side='left' 并新增离散特征等价性单测。
- 修复 AdaBoost 在全常量特征下产生 alpha=-6.91 负权重的缺陷，加入 best_err>=0.5-1e-12 早停保护。
- 对齐 GBDT/HistGBDT/BaggedTrees 容量（45 棵树, d=2），扩展至 12 种子，新增 PR-AUC 面板、AUC=0.50/Log-Loss=0.693 随机基线与零起点耗时图，经 view_file 实图复验。

## 参考项目与文献

- https://www.cis.upenn.edu/~mkearns/teaching/COLT/adaboost.pdf
- https://projecteuclid.org/journals/annals-of-statistics/volume-29/issue-5/Greedy-function-approximation-A-gradient-boosting-machine/10.1214/aos/1013203451.short
- https://proceedings.neurips.cc/paper/6907-lightgbm-a-highly-efficient-gradient-boosting-decision-tree.pdf
- https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html
- https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.GradientBoostingClassifier.html
