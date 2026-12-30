# Review & Remediation Log — P04 (imbalance-smote-vs-classweight-vs-focal-vs-threshold-lab--g15u--p04)

- **Batch**: `20261230-g15u`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复独立评审发现的 CRITICAL 数学缺陷：fit_focal_loss_gd 在 |z|>16 时因 1/pt_safe 截断导致梯度衰减 7200x，重写为解析消元形式 focal_loss_dz（经有限差分单测覆盖 z∈[-20,20] 验证精度 1e-5）。
- 修复 SMOTE 距离矩阵大偏移灾难性相消（引入均值中心化）及 pr_auc_score 在并列分数下的顺序依赖缺陷。
- 对齐 300 步 GD 预算，改用分层划分并在 1:80 扩容至 N=8000；图表升级为 4 联图（新增 PR-AUC 面板、ECE 面板用粗虚线解决 Baseline BCE 被遮挡问题、耗时零起点并补全 IQR），经 view_file 实图复验。

## Post-Remediation Verification

单线程 10 种子（1:5..1:80, 统一 300 GD 步）实测：核心发现是五类方法在 1:80 下的排序指标 PR-AUC 几乎完全不变（0.3415–0.3464，极差仅 0.0049），但决策阈值与先验偏移决定成败——Threshold-Tuned 在 1:80 下取得最高 F1=0.3215（对比 Baseline BCE 0.0000、Class-Weight 0.1110、SMOTE 0.1155、Focal Loss 0.1815）且完整保留低校准误差 ECE=0.0165（较 Class-Weight 0.2290 / SMOTE 0.2092 / Focal 0.2316 低约 13x）。
