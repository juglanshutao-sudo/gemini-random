# 线性链条件随机场（Linear-Chain CRF）前向-后向、对数配分与 Viterbi 解码仿真器

- **批次 / 槽位**: `20261230-g17w` / `P14`
- **类别 / 标签**: `E` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/linear_crf.py`
- **独立评审**: 1 独立交互与系统评审 (Interactive/Systems QA)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

纯 NumPy 从零实现的线性链 CRF 概率图模型引擎，完整提供对数域前向-后向算法、精确对数配分函数 log Z(x)、边际后验概率、Viterbi 最大后验解码以及带正确样本量缩放 L2 正则的批量梯度训练。

## 核心机制

全流程采用稳定 logsumexp 避免指数下溢，精确处理全 -inf 掩码转移矩阵不产生 NaN，并对数似然梯度经有限差分数值梯度检验（误差 <1e-6）。

## V2–V3 实测结果与验收结论

全部单元测试 PASS（涵盖 L=0 空序列保护、全 -inf 掩码转移零 NaN、前向/后向 log Z(x) 严格一致、精确边际概率与有限差分梯度对拍）。

## V2 独立对抗评审整改摘要

- 修复空序列 L=0 索引崩溃与全 -inf 输入导致 logsumexp 产生 NaN 的数值缺陷。
- 修复 fit() 中 L2 正则项未按 batch 大小一致缩放的梯度偏差问题。

## 参考项目与文献

- https://www.cs.columbia.edu/~jebara/6772/papers/crf.pdf
- https://arxiv.org/abs/1011.4088
- https://sklearn-crfsuite.readthedocs.io/
