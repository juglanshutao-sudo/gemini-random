# 一维快速卷积四引擎基准台 (Direct vs Single-Shot FFT vs Overlap-Add vs Overlap-Save)

- **批次 / 槽位**: `20261231-g35y` / `P01`
- **类别**: `Category F` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/benchmark.py`

## 项目简介
在单线程 BLAS、预热与 GC 隔离下（5 种子），系统对比 Direct Time-Domain、Single-Shot FFT、Overlap-Add (OLA) 与 Overlap-Save (OLS) 在 N=1,024..65,536 与 K=64..1,024 下的延迟、配对加速比及相对 L2 数值误差。

## 核心机制与 V2 整改亮点
V2 扩展核长扫描至 K=1,024 实证 OLA/OLS 3.31×/3.27× 加速交叉点，采用按种子配对加速比（中位数±IQR）并增加 block_size 参数校验与多核边界单测。

## 关键实测指标
N=65,536, K=1,024 (5 seeds): Direct 5.047 ms | OLA 1.533 ms (3.31x, rel L2 4.70e-16) | OLS 1.561 ms (3.27x, rel L2 4.69e-16) | Single-Shot FFT 5.521 ms (0.91x, rel L2 4.41e-16).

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
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

**差距分析**：相较 scipy.signal.oaconvolve/fftconvolve 仅暴露最终结果，本项目显式分离单次全长 FFT 与分段 OLA/OLS 的缓存局部性差异，并以按种子配对加速比与 IEEE-754 误差基线量化真实交叉点。
