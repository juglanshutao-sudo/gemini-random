# 极端类别不平衡（1:19）重采样与代价敏感学习（SMOTE/欠采样/类别权重）12 种子对照实验室

- **项目 ID**：`smote-undersample-classweight-imbal-lab--gem37f4--p12`
- **所属批次**：`20261231-gem-37f4`（槽位 `P12`，类别 `D` — 探索研发与对照基准实验室）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立只读评审员

## 项目简介
在 12 种子 1:19 类别不平衡二分类任务上系统对比 Plain-LR、ClassWeight、Undersample 与 SMOTE。SMOTE 在固定阈值 F1@0.5 上显著领先（0.3664 vs ClassWeight 0.2876, t=+9.415；vs Plain-LR 0.1269, t=+11.221），但阈值无关的 PR-AUC 四法高度持平（Plain-LR 0.4448, SMOTE 0.4418, ClassWeight 0.4373；SMOTE vs ClassWeight t=+1.449, vs Plain-LR t=-1.259 均不显著）。官方结论：部分成立。

## 探索实验结论
- **官方结论标签**：`部分成立`
- **独立评审人次**：3 名独立只读评审员
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 3 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：3 名独立评审确认无数据泄露且部分成立结论诚实，并指出 F1@0.5 增益主要来自先验/阈值偏移且代码漏检 SMOTE_vs_Plain_PRAUC；V3 补全 SMOTE_vs_Plain_PRAUC 配对检验（t=-1.259）并纳入 H1 判定逻辑，在报告中如实披露阈值偏移机制，维持部分成立结论。

## 权威参照
- [Chawla, N. V. et al. (2002) — SMOTE: Synthetic Minority Over-sampling Technique, JAIR 16](https://www.jair.org/index.php/jair/article/view/10302)
- [Saito, T. & Rehmsmeier, M. (2015) — The Precision-Recall Plot Is More Informative than the ROC Plot on Imbalanced Datasets, PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432)
- [Elor, Y. & Averbuch-Elor, H. (2022) — To SMOTE, or not to SMOTE?](https://arxiv.org/abs/2201.08528)
