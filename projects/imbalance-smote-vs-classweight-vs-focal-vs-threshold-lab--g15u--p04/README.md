# 极端类别不平衡治理与概率校准对比实验室 (SMOTE vs Class-Weight vs Focal Loss vs Threshold)

- **批次 / 槽位**: `20261230-g15u` / `P04`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

从零实现基准 BCE、逆频次类权重、仅训练集 SMOTE 过采样、精确解析梯度 Focal Loss 与无泄露内层验证集阈值调优五类方案，在 1:5 至 1:80 极端不平衡梯度下联合评测 F1、PR-AUC、10-Bin 校准误差 ECE 与单线程耗时。

## 核心机制

采用分层训练/验证/测试划分并随不平衡度动态扩大样本量（1:80 时 N=8000 确保每种子测试集正样本充足），统一 300 步梯度下降预算，严格保证标准化、SMOTE 与阈值搜索零数据泄露。

## V2–V3 实测结果与验收结论

单线程 10 种子（1:5..1:80, 统一 300 GD 步）实测：核心发现是五类方法在 1:80 下的排序指标 PR-AUC 几乎完全不变（0.3415–0.3464，极差仅 0.0049），但决策阈值与先验偏移决定成败——Threshold-Tuned 在 1:80 下取得最高 F1=0.3215（对比 Baseline BCE 0.0000、Class-Weight 0.1110、SMOTE 0.1155、Focal Loss 0.1815）且完整保留低校准误差 ECE=0.0165（较 Class-Weight 0.2290 / SMOTE 0.2092 / Focal 0.2316 低约 13x）。

## V2 独立对抗评审整改摘要

- 修复独立评审发现的 CRITICAL 数学缺陷：fit_focal_loss_gd 在 |z|>16 时因 1/pt_safe 截断导致梯度衰减 7200x，重写为解析消元形式 focal_loss_dz（经有限差分单测覆盖 z∈[-20,20] 验证精度 1e-5）。
- 修复 SMOTE 距离矩阵大偏移灾难性相消（引入均值中心化）及 pr_auc_score 在并列分数下的顺序依赖缺陷。
- 对齐 300 步 GD 预算，改用分层划分并在 1:80 扩容至 N=8000；图表升级为 4 联图（新增 PR-AUC 面板、ECE 面板用粗虚线解决 Baseline BCE 被遮挡问题、耗时零起点并补全 IQR），经 view_file 实图复验。

## 参考项目与文献

- https://www.jair.org/index.php/jair/article/view/10302
- https://arxiv.org/abs/1106.1813
- https://arxiv.org/abs/1708.02002
- https://openaccess.thecvf.com/content_ICCV_2017/papers/Lin_Focal_Loss_for_ICCV_2017_paper.pdf
- https://imbalanced-learn.org/stable/references/generated/imblearn.over_sampling.SMOTE.html
- https://scikit-learn.org/stable/modules/calibration.html
- https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TunedThresholdClassifierCV.html
