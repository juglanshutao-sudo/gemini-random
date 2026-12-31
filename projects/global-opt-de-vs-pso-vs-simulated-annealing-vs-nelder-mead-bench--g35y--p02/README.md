# 全局多峰优化四求解器基准台 (DE vs PSO vs Adaptive SA vs Multi-Start Nelder-Mead)

- **批次 / 槽位**: `20261231-g35y` / `P02`
- **类别**: `Category F` | **阶段**: `V3` | **状态**: `completed_local_pending_remote_push`
- **入口**: `src/benchmark.py`

## 项目简介
在统一 2,400 函数评估预算与 8 种子下，对比 Differential Evolution、Particle Swarm (PSO)、Adaptive Simulated Annealing 与 Multi-Start Nelder-Mead 在 Rastrigin、Ackley、Rosenbrock、Griewank (D=2,4,8) 上的 FE 对齐收敛与耗时帕累托。

## 核心机制与 V2 整改亮点
V2 实现严格按 FE 网格对齐的收敛曲线插值、硬预算截断（含 budget<pop_size 保护）、求解器执行顺序随机化与预热，并标注 Panel D 全部 16 个散点。

## 关键实测指标
D=4, 2400 FEs (8 seeds): Rastrigin PSO 9.95e-1 (12.8 ms) vs DE 4.54 (56.9 ms); Rosenbrock Multi-Start NM 1.30e-9 (41.2 ms) vs DE 3.48e-2; Ackley NM 7.99e-7 / PSO 2.57e-6.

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
- https://github.com/scipy/scipy/blob/main/scipy/optimize/_differentialevolution.py
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

**差距分析**：相较 scipy.optimize 独立求解器各自采用迭代次数而非统一 FE 预算，本项目强制统一严格函数评估计数器与 FE 对齐轨迹，真实暴露群体算法与多起点局部搜索在不同地形上的优势边界。
