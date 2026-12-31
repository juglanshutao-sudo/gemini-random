# Radon 断层重建四引擎基准台 (FBP Ram-Lak vs FBP Hann vs SART vs CGLS Tikhonov)

- **批次与槽位**: `20261231-g39c` / `P02`
- **类别**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/benchmark.py`

## 项目概述
采用 2× 超采样无逆犯罪（non-inverse-crime）前向投影模型，在单线程 BLAS、5 种子×稀疏角度（12–48）与无先知噪声（1%–22%）下，对比 FBP (Ram-Lak / Hann)、SART 与 Tikhonov-CGLS 重建精度与耗时。

## 核心实现与 V2 整改要点
V2 修复 R2 发现的 FBP 2× 振幅归一化缺陷（新增未裁剪单位圆盘中心均值∈[0.85,1.15] 回归测试）、移除 R1 指出的 CGLS 噪声先知 σ 泄露（改为固定非先知 λ=0.5）、引入 2× 超采样无逆犯罪正演并修正 Panel D 反向标签引线；32 角度 5% 噪声下 FBP (Ram-Lak) NRMSE 降至 0.193 [0.191, 0.193]（0.566 ms，较 CGLS 16.128 ms 提速 28.5×），CGLS 0.216、SART 0.261，且在 22% 高噪声下固定 λ=0.5 的 CGLS 呈现典型过拟合交叉。

## 参考项目
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

## 真实需求证据
- N/A（非真实需求审计类项目）

## 评审与验证
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉验证**: `passed_real_png_visual_inspection`
- **自动化测试**: `python3 -m unittest discover -s tests -p "test_*.py" -v`（全部通过）
