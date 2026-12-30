# CART 决策树与随机森林袋外误差 (OOB) 及置换重要性仿真器

- **批次 / 槽位**: `20261230-g13s` / `P14`
- **类别 / 标签**: `E` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/forest_sim.py`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `not_applicable_library`

## 项目简介

纯 Python/NumPy 从零实现 Gini 不纯度 CART 分类决策树、自助采样（Bootstrap）随机森林、无泄露袋外误差（OOB Score）与基于随机打乱的置换特征重要性（Permutation Importance）分析工具。

## 核心机制

对比单棵深 CART 树与多棵特征随机子空间集成森林的泛化方差，通过 OOB 样本在未参与训练的子树上直接评估泛化精度，并提供 `permutation_importance` 克服基尼重要性对高基数/噪声特征的偏置。

## V2–V3 实测结果与验收结论

全部 V2 树集成与特征重要性单元测试 PASS：验证随机森林测试准确率与 OOB 估计高度吻合且稳定优于单棵过拟合 CART 树，置换重要性准确将真实信号特征排在纯噪声特征之前，CLI 演示入口可直接输出 JSON 评估报告。

## V2 独立对抗评审整改摘要

- 新增多重复随机打乱的 `permutation_importance` 实现，弥补仅依赖 MDI 基尼重要性的局限。
- 补充可直接运行的命令行入口（`python3 src/forest_sim.py`），支持一键运行 CART vs RF OOB 对比实验并输出结构化指标。

## 参考项目与文献

- https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf
- https://scikit-learn.org/stable/modules/ensemble.html
- https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html
- https://scikit-learn.org/stable/modules/generated/sklearn.inspection.permutation_importance.html
