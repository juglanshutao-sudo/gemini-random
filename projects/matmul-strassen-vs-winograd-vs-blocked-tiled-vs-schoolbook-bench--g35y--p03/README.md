# 稠密矩阵乘法四算法基准台 (Strassen vs Winograd vs Blocked Tiled vs Schoolbook)

- **批次 / 槽位**: `20261231-g35y` / `P03`
- **类别**: `Category F` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/benchmark.py`

## 项目简介
在单线程 BLAS 约束下（5 种子），以 NumPy BLAS (A @ B) 为天花板参照，定量对比 Schoolbook、Blocked Tiled、Strassen 与 Winograd 在 N=64..512 的吞吐量及内维病态尺度（1x/10^4x/10^8x）下的大数吃小数误差漂移。

## 核心机制与 V2 整改亮点
V2 引入 NumPy BLAS 基准线、改用内维对角放缩矩阵构造真实的 Strassen/Winograd 抵消误差实验，并支持任意非方阵与非 2 幂尺寸自动填充。

## 关键实测指标
N=512: NumPy BLAS 5.007 ms (53.61 GFLOP/s) | Blocked 26.519 ms (10.12) | Winograd 27.779 ms (9.66) | Strassen 30.359 ms (8.84) | Schoolbook 237.934 ms (1.13). N=128 inner scale 10^8: Strassen 1.66e-10 / Winograd 3.39e-10 vs Blocked 3.99e-16.

## V2 基准对比图
![Benchmark](assets/benchmark.png)

## 快速运行与复验
```bash
# 运行自动化测试
python3 -m unittest discover -s tests -p "test_*.py" -v

# 运行主入口
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. python3 src/benchmark.py
```

## 参照项目与差距分析
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy
- https://github.com/python-control/Slycot

**差距分析**：相较教科书式 Strassen 示例忽略高精度抵消代价与 BLAS 叶节点效应，本项目同时量化实用叶节点下的有效吞吐与内维极端量级下的 $10^6\times$ 相对误差漂移。
