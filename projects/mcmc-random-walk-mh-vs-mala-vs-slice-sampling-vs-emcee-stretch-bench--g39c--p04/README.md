# MCMC 四采样器基准台 (Adapted RWMH vs Adapted MALA vs Neal Slice Sampling vs Affine Stretch emcee)

- **批次与槽位**: `20261231-g39c` / `P04`
- **类别**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/benchmark.py`

## 项目概述
在单线程 BLAS、5 种子×各向异性条件数 κ∈[1,500] 与维度 D∈[2,12] 下，以统一初始化、等量采样预算与马氏均值误差对比自适应 RWMH、自适应 MALA、Neal 切片采样与仿射伸缩采样（emcee）。

## 核心实现与 V2 整改要点
V2 修复 R2 发现的切片采样收缩耗尽未恢复 x[j] 的 P0 缺陷并实现 Neal (2003) 随机步出预算拆分 (J, K) 与非有限对数概率保护；按 R1 引入 Robbins-Monro 预热步长自适应（RWMH 目标 0.234、MALA 目标 0.574，实测 D=8 下 MALA 接受率 0.585、RWMH 0.229）、修复 emcee 集成链 ESS 虚高并统一采样预算与马氏误差指标；按 R3 修复 Panel D 标签重叠。实测 D=8、κ=50 下 Slice Sampling 效率达 4672.6 ESS/s（马氏误差 0.091），Affine Stretch 1309.9 ESS/s（误差 0.328），RWMH 1271.7 ESS/s（误差 0.715），MALA 520.6 ESS/s（误差 0.272）。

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
