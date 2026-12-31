# 边缘保持去噪四引擎基准台 (Bilateral vs Perona-Malik vs Guided Filter vs Non-Local Means)

- **批次与槽位**: `20261231-g39c` / `P01`
- **类别**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/benchmark.py`

## 项目概述
在单线程 BLAS、5 种子×多噪声 σ∈[0.04,0.18] 与图像尺寸 N∈[32,128] 下，系统评测双边滤波、Perona-Malik 各向异性扩散、导向滤波与非局部均值（NLM）的 PSNR、边缘保持指数 EPI 与运行延迟。

## 核心实现与 V2 整改要点
V2 修复 make_phantom 忽略 seed 的问题，引入自适应重复计时窗口消除 Guided Filter 亚毫秒抖动，补充有限性/形状/稳定性边界校验，并修复 Panel C 对数轴刻度稀疏问题；实测 N=96、σ=0.10 下 Non-Local Means 达最高 PSNR 31.867 dB [31.612, 31.878]（14.345 ms），Perona-Malik 兼顾最高 EPI 0.977 与 PSNR 30.398 dB（1.557 ms），Guided Filter 最快 0.610 ms（较 NLM 提速 23.5×，PSNR 25.096 dB）。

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
