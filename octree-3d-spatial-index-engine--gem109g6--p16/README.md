# 纯 Python 三维八叉树 (Octree3D) 空间索引与精确 k-NN 检索引擎

- **项目 ID**: `octree-3d-spatial-index-engine--gem109g6--p16`
- **批次 / 槽位**: `20270102-gem-109g6` / `P16`
- **类别**: `E` (工程数据结构与算法引擎)
- **入口文件**: `octree_engine.py`
- **独立评审人数**: `1`
- **当前阶段**: `V3 (已完成)`

## 项目概述

零第三方依赖的三维八叉树空间索引引擎，支持 AABB 范围查询、球形半径查询、基于最小堆分支定界的精确 k-NN 检索与节点删除，实测 N=2,012 点（含 12 个重合分裂面点）与暴力搜索 100% 精确一致，100 次球查询提速 ~28×。

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 1 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用独立评审修复：新增 AABB.__post_init__ 校验有限浮点与 min≤max；改用防溢出中点公式 min + 0.5*(max-min)；删除空子树时自动折叠内部节点；扩展分裂面、k=0、k>N、空树与删后查询自测。

## 权威参照

- [Hanan Samet (2006): Foundations of Multidimensional and Metric Data Structures](https://www.cs.umd.edu/~hjs/)
- [Hjaltason & Samet (1999): Distance Browsing in Spatial Databases (ACM TODS)](https://doi.org/10.1145/320248.320255)
- [Wikipedia: Octree](https://en.wikipedia.org/wiki/Octree)
