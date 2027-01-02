# 支持向量机 Platt SMO 线性与 RBF 核间隔模拟器 (SVM SMO Linear vs RBF Margin Simulator)

- **批次 / 槽位**: `20261230-g15u` / `P14`
- **类别 / 标签**: `E` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/svm_smo.py`
- **独立评审**: 1 独立评审 (Interactive / Physics / Systems)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

从零实现的 Platt 序列最小最优化（SMO）支持向量机内核，支持线性核、多项式核与 RBF 高斯核，内置增量误差缓存、二阶启发式选对与 KKT 对偶平衡验证。

## 核心机制

维护 O(n) 增量更新误差缓存 E 与 argmax |Ei - Ej| 二阶启发式选择搭档乘子 j，自动保留原始二分类标签集合并暴露 converged_/n_passes_ 收敛元数据。

## V2–V3 实测结果与验收结论

通过线性可分 KKT 约束 sum(alpha*y)=0（误差 <1e-5）与 {-1,+1} 原始标签保真测试、同心圆 RBF 核 >95% 分类准确率测试以及单类别 ValueError 防护测试。

## V2 独立对抗评审整改摘要

- 引入增量误差缓存 E 与 Platt 二阶启发式 argmax |Ei-Ej| 替代每步 O(n) 全量重算与随机选 j。
- 修复 predict() 硬编码返回 {0,1} 忽略原始 {-1,+1} 标签的问题，新增 classes_/converged_/n_passes_ 元数据与单类别输入拦截。

## 参考项目与文献

- https://www.microsoft.com/en-us/research/wp-content/uploads/1998/04/sequential-minimal-optimization.pdf
- https://www.marenglenbiba.net/dm/cortes_vapnik95.pdf
- https://scikit-learn.org/stable/modules/generated/sklearn.svm.SVC.html
- https://sklearn.org/1.8/auto_examples/svm/plot_svm_margin.html
