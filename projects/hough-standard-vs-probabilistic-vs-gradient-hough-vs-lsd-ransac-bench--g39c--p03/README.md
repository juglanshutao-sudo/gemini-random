# 二维直线检测四算法基准台 (Standard Hough vs Probabilistic Hough vs PCA-Gradient Hough vs Sequential RANSAC)

- **批次与槽位**: `20261231-g39c` / `P03`
- **类别**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/benchmark.py`

## 项目概述
在单线程 BLAS、5 种子×高杂波外点率（15%–72%）与位置噪声 σ∈[0.01,0.085] 下，对比标准 Hough、渐进配对随机 Hough、局部 k-NN PCA 梯度 Hough 与序列 RANSAC 的 F1 精度与耗时。

## 核心实现与 V2 整改要点
V2 修复 R2 发现的 sequential_ransac 在 θ=π→0 边界翻转 ρ 符号的 P0 缺陷与周期性 θ-ρ NMS 越界抑制；按 R1 评审移除梯度 Hough 的先知法向（改用噪声点云局部 k-NN PCA 法向估计）、将 Probabilistic Hough 升级为真实随机点对投票剥离算法并拉高噪声/外点难度打破 F1=1.0 天花板；按 R3 修复 Panel D 三标签重叠。55% 外点率下 Standard Hough（0.747 ms）与 Sequential RANSAC（10.634 ms）均达 F1=1.000 [0.800, 1.000]，而 PCA-Gradient Hough 与 Probabilistic Hough 降至 0.600。

## 参考项目
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/hukenovs/chaospy

## 真实需求证据
- N/A（非真实需求审计类项目）

## 评审与验证
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉验证**: `passed_real_png_visual_inspection`
- **自动化测试**: `python3 -m unittest discover -s tests -p "test_*.py" -v`（全部通过）
