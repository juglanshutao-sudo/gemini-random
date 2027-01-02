# QR 分解正交性退化基准台 (CGS vs MGS vs Givens vs Householder)

- **批次 / 槽位**: `20261231-g35y` / `P04`
- **类别**: `Category F` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/benchmark.py`

## 项目简介
在条件数 κ(A)=10^2..10^10 与维度 N=16..64（5 种子）下，量化 Classical GS、Modified GS、Givens 旋转与 Householder 反射的正交性损失 ||Q^T Q - I||_F、后向残差与耗时帕累托前沿。

## 核心机制与 V2 整改亮点
V2 统一宽矩阵 m<n 输出形状与秩亏零列正交性保护，补全 JSON 环境元数据，修复 Givens 曲线遮挡与 Matplotlib 数学公式排版并清晰标注 Panel D 帕累托簇。

## 关键实测指标
N=48, kappa=1e10 (5 seeds): CGS orth=9.95e+00 (0.453 ms) | MGS orth=3.36e-07 (0.753 ms) | Householder orth=6.30e-15 (1.302 ms) | Givens orth=7.08e-15 (10.404 ms). All recon errors 2.29e-16..7.54e-16.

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

**差距分析**：相较通用线性代数库仅暴露 LAPACK Householder 接口，本项目在同一条件数生成框架下复现 CGS $O(\varepsilon\kappa^2)$、MGS $O(\varepsilon\kappa)$ 与 Householder/Givens $O(\varepsilon)$ 正交性层级。
