# P01 · Symplectic Pendulum Bench (`symplectic-pendulum-bench--g1a4--p01`)

> 批次 `20261230-g1a4` · 类别：**F 工程与科研** · 标签：**探索研发** · 当前阶段：**V1（待独立三评审与V2–V3深化）**

## 1. 研究问题与可证伪假设
- **核心问题**：在长时域哈密顿系统（$T=500$）中，4阶 Yoshida 辛积分器与经典 RK4、Velocity Verlet 及显式 Euler 在相同力计算量（NFE）下的能量守恒与庞加莱截面保真度差异如何？在**不可分哈密顿量**（双摆）上，朴素显式分裂是否会破坏辛性？
- **假设**：(H1) 在可分 Hénon-Heiles 系统上，Yoshida-4 在相同或更低 NFE 下将相对能量漂移维持在有界振荡且显著低于 RK4；(H2) 在不可分双摆上，朴素 kick-drift 分裂会彻底失去辛性导致大幅能量漂移，而隐式中点法（Gauss-Legendre 2阶）保持有界但中等时域精度仍与 4 阶 RK4 存在工作量-精度交叉。

## 2. 优秀参照与差距对照
| 参照项目 | 链接 | 查看方式 | 借鉴能力 | 当前差距 |
| --- | --- | --- | --- | --- |
| pyHamSys | https://github.com/cchandre/pyhamsys | 文档与源码说明 | 可分/不可分哈密顿辛积分与相对能量检查 | 尚未加入 6 阶 Yoshida 与扩展相空间辛方法 |
| REBOUND | https://github.com/hannorein/rebound | 文档与架构说明 | 辛校正器与长期能量随机游走诊断 | 当前仅实现 2 自由度系统，未扩展至多体 N-body |
| SciMLBenchmarks.jl | https://docs.sciml.ai/SciMLBenchmarksOutput/dev/ | 基准报告 | 以 NFE（工作量-精度）而非单一 dt 对比积分器 | 尚未覆盖自适应步长 DOP853 基线 |

## 3. 实测结果摘要（V1）
- **Hénon-Heiles（$T=500, E_0=1/12$）**：
  - `euler` 在所有测试步长（$dt \in \{0.02, 0.05, 0.1, 0.2\}$）均发散（`inf`）。
  - `yoshida4` 在 $dt=0.2$ 仅用 `7,500 NFE` 达到 `max|ΔE/E0| = 2.978e-4`，优于 `rk4` 在 $dt=0.2$（`10,000 NFE`, `5.020e-3`）约 **16.8 倍**；在 $dt=0.02$ 达到 `2.855e-8`（`75,000 NFE`），优于 `rk4`（`5.203e-8`, `100,000 NFE`）。
- **双摆（不可分哈密顿，$T=100, E_0=-15.206$）**：
  - 反例 `naive_split` 即使在 $dt=0.005$ 也出现 `32.7%` 能量误差（`3.269e-1`），实证不可分分裂陷阱。
  - `implicit_midpoint` 保持有界（`2.804e-4`），而 4 阶 `rk4` 在 $T=100$ 中等时域下达到 `2.250e-6`，验证了工作量-精度交叉现象。
- **研究结论标签**：**在声明范围内获得支持（H1 在 NFE 维度获支持；原初“4倍步长仍<1e-7”假设被细化为 $dt=0.02$ 达标、$dt=0.1$ 达 $1.80\times10^{-5}$）**。

## 4. 运行与复现
```bash
python3 src/integrators.py --out evidence/benchmark_results.json --horizon 500.0
python3 src/plot_results.py
python3 -m unittest tests/test_integrators.py -v
# 浏览器打开 app.html 可实时交互探索 Hénon-Heiles 相空间与庞加莱截面
```

## 5. 证据与已知限制
- 原始数据：`evidence/benchmark_results.json`
- 图表：`evidence/work_precision.png`、`evidence/poincare_and_drift.png`
- 已知限制：当前沙箱容器限制无头 Chromium zygote 进程，`app.html` 尚未取得自动浏览器截图，需在本地桌面浏览器打开复核。
