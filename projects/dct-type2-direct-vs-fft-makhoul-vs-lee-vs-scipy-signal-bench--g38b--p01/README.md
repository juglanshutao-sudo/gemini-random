# 离散余弦变换 DCT-II 四引擎基准台 (Direct O(N²) vs Makhoul N-FFT vs Lee 1984 Radix-2 vs SciPy PocketFFT)

- **批次 / 槽位**: `20261231-g38b` / `P01`
- **分类**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 简介
在单线程 BLAS、5 种子×重复计时与信号长度 N∈[64, 1024] 下，无缓存公平对比 Direct O(N²) 矩阵、Makhoul N-FFT、Lee (1984) 递归 Radix-2 与 SciPy PocketFFT 四种 DCT-II/IDCT-III 引擎的延迟、加速比、往返 L2 误差与 10% 能量压缩 PSNR。

## 核心机制与 V2 整改实测
V2 移除隐藏 O(N²) 构建开销的 _COS_CACHE/_TWIDDLE_CACHE 并补齐真正符合 slug 的 Lee (1984) Radix-2 分治递归引擎，改用非对称 [Q25, Q75] 误差棒与无重叠 Pareto 标注；实测 N=1024 下 SciPy PocketFFT 仅 0.01064 ms [0.01053, 0.0108]（较 Direct 12.94 ms 提速 1216×，往返误差 3.81e-16），Makhoul N-FFT 0.03589 ms（提速 361×，误差 3.71e-16），Lee (1984) Radix-2 为 5.516 ms（在 N≥512 反超 Direct，误差 6.28e-16），四种引擎 10% 系数重建 PSNR 均为 31.82 dB。

![Benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**: SciPy PocketFFT 与 NumPy 提供底层变换但未在统一单线程无缓存口径下横向量化 Direct、Makhoul N-FFT、Lee (1984) Radix-2 与 PocketFFT 的往返机器精度与能量压缩一致性；本基准台填补了端到端无缓存实测与帕累托可视化空白。

## 独立对抗评审摘要
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉检查**: `passed_real_png_visual_inspection`
- **结论**: R1 指出 V1 的 _COS_CACHE/_TWIDDLE_CACHE 掩盖了 Direct O(N²) 构建开销且缺少 Lee (1984) 算法；R2 审查了正交归一化与非 2 次幂边界行为；R3 指出 Panel D 中 SciPy PocketFFT 与 Makhoul N-FFT 标签重叠及对称 IQR 误差棒失真。V2 全部修复并完成 4 面板 V2 图表视觉复验。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
