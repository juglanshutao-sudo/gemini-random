# 生成式与判别式分类器决策边界及校准度模拟器 (NB vs Logistic vs LDA vs QDA)

- **批次 / 槽位**: `20261230-g14t` / `P14`
- **类别 / 标签**: `E` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/prob_classifiers.py`
- **独立评审**: 1 独立评审 (Interactive/Visual/AI/Systems)
- **视觉复验**: `not_applicable_library_sim`

## 项目简介

从零实现高斯朴素贝叶斯、L2 逻辑回归、线性判别分析（LDA）与二次判别分析（QDA），在强相关特征、异方差椭圆与小样本场景下对比准确率、负对数似然（NLL）与期望校准误差（ECE），复现 Ng & Jordan (2001) 生成 vs 判别学习曲线。

## 核心机制

采用基于 `np.linalg.pinv` 与特征值裁剪的奇异协方差安全求逆，防止低秩/共线样本崩溃；对单类别非法输入显式抛出 `ValueError`，并引入 10-bin 期望校准误差（ECE）定量评估概率校准质量。

## V2–V3 实测结果与验收结论

全部 V2 分类器单测 PASS：验证异方差场景 QDA 显著优于线性边界（>=0.75）、相关特征下 LDA/Logistic 校准优于朴素贝叶斯、单类输入抛出 ValueError、奇异协方差无崩溃及 ECE 计算精准。

## V2 独立对抗评审整改摘要

- 新增期望校准误差（ECE）指标与单类别训练集显式 `ValueError` 防护。
- 在 LDA/QDA 中引入基于 `pinv`/正则化的奇异协方差安全求逆，消除共线特征下的线性代数奇异矩阵崩溃。

## 参考项目与文献

- https://proceedings.neurips.cc/paper_files/paper/2001/file/7b7a53e239400a13bd6be6c91c4f6c4e-Paper.pdf
- https://scikit-learn.org/stable/modules/lda_qda.html
- https://scikit-learn.org/stable/modules/generated/sklearn.naive_bayes.GaussianNB.html
- https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html
