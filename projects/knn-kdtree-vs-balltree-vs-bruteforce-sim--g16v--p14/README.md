# 精确 k-NN 空间索引剪枝仿真器 (KD-Tree vs Ball-Tree vs Brute Force)

- **批次 / 槽位**: `20261230-g16v` / `P14`
- **类别 / 标签**: `E` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/spatial_knn.py`
- **独立评审**: 1 独立评审 (Interactive & Systems)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

从零实现轴对齐方差切分 KD-Tree、两枢轴最远点投影切分 Ball-Tree（Omohundro 1989）与暴力线性扫描三类精确 k 近邻索引，统计距离计算次数与低维/高维剪枝效率并严格验证 Top-k 精确等价。

## 核心机制

Ball-Tree 采用质心最远点两枢轴投影切分构造紧致超球包络并利用三角不等式剪枝，同时为 KD-Tree 与 Ball-Tree 补齐 k<=0 与空数据集零异常保护。

## V2–V3 实测结果与验收结论

Python 单元测试 2/2 通过（d=3 下 KD-Tree 与 Ball-Tree 距离计算量均低于暴力法 40%–50% 且结果 100% 一致；k=0、空数据集与 d=16 高维对拍均零异常通过）。

## V2 独立对抗评审整改摘要

- 修复 P0 崩溃漏洞：在 KDTreeIndex.query 与 BallTreeIndex.query 入口增加 k<=0 或空树早退，消除 heap[0] 越界 IndexError 与空数组 np.mean 产生 NaN/RuntimeWarning。
- 将 BallTreeIndex 切分升级为经典两枢轴最远点投影切分，补齐 k=0、空数据集与 d=16 高维精确对拍单测。

## 参考项目与文献

- https://www.semanticscholar.org/paper/Multidimensional-binary-search-trees-used-for-Bentley/cc73bacd6a00442570d15e122604ad6862b8663d
- https://steveomohundro.com/wp-content/uploads/2009/03/omohundro89_five_balltree_construction_algorithms.pdf
- https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.NearestNeighbors.html
- https://scikit-learn.org/stable/modules/neighbors.html
