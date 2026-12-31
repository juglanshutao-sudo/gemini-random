# 自适应数值求积四引擎基准台 (Adaptive Simpson vs Romberg vs Gauss-Kronrod G7/K15 vs Nested Fejér-II)

- **批次 / 槽位**: `20261231-g37a` / `P04`
- **类别**: `F`（探索研发：`True`，真实需求：`False`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/benchmark.py`

## 项目简介
跨 5 组参数化随机种子与三类典型被积函数族（Runge 尖峰、代数端点奇异 √x·ln(1+x)、高频衰减振荡），对比 Adaptive Simpson、Romberg、Gauss-Kronrod (G7/K15) 与嵌套 Fejér Type-II 在 tol∈[1e-4, 1e-12] 下的求值次数、绝对误差与延迟。

## 核心机制与 V2 整改亮点
V2 将 Fejér Type-II 升级为真正复用旧节点的嵌套倍增求积（减少约 2× 函数求值）、采用堆驱动优先级队列替换 O(k) 线性扫描、引入 5 种子参数化被积函数族、补充 tol<=0 校验并优化 Panel D 引线防遮挡；实测 tol=1e-12 振荡族下 Fejér-II 仅 63 次求值（0.028 ms，误差 1.01e-16）完胜 Adaptive Simpson（7,553 次 / 1.690 ms），而端点奇异族下 Gauss-Kronrod 以 285 次求值（0.091 ms，误差 2.66e-15）居首，Romberg 退化至 16,385 次求值。

## 基准图表
![V2 Benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/hukenovs/chaospy

**差距分析**：SciPy `quad` 仅封装 QUADPACK 难以跨族横向比较谱嵌套求积与自适应多项式求积的求值效率边界；本基准台在统一误差与求值计数口径下清晰刻画四引擎的适用区间。

## 独立对抗评审与复验
- **评审覆盖**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **评审摘要**：R1 指出 V1 单一确定性被积函数无种子方差且堆管理为 O(k) 扫描；R2 指出缺少 tol<=0 校验且 Fejér-II 未复用嵌套节点导致约 2× 冗余求值；R3 指出 Panel D 中 Gauss-Kronrod 标签与数据点碰撞。V2 全部修复并完成视觉复验。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
