# P04 · Adaptive Mesh Heat FDM (`adaptive-mesh-heat-fdm--g1a4--p04`)

> 批次 `20261230-g1a4` · 类别：**F 工程与科研** · 标签：**探索研发** · 当前阶段：**V1（待独立三评审与V2–V3深化）**

## 1. 研究问题与可证伪假设
- **核心问题**：在含 $270^\circ$ 内凹拐角奇异性的 L 形散热片局部热点问题上，梯度驱动的两级局部加密（33×33 粗网 + 97×97 局部细网补丁）相比均匀显式 FDM 与带 Rannacher 启动的 Crank-Nicolson ADI，能否在 $<35\%$ 自由度（DoF）下将峰值温度误差控制在 $<1\%$？
- **解析验证**：在平滑矩形域 $[0,1]^2$ 上对照解析傅里叶解 $u(x,y,t)=\sin(\pi x)\sin(\pi y)e^{-2\alpha\pi^2 t}$ 验证二阶空间收敛。

## 2. 优秀参照与差距对照
| 参照项目 | 链接 | 查看方式 | 借鉴能力 | 当前差距 |
| --- | --- | --- | --- | --- |
| FiPy | https://github.com/usnistgov/fipy | 文档与架构 | 瞬态扩散隐式时间步与残差容差设定 | 当前仅支持结构化有限差分，未支持非结构化有限体积 |
| deal.II step-26 | https://dealii.org/current/doxygen/deal.II/step_26.html | 官方教程 | 瞬态热方程 Rannacher 启动与自适应细化流程 | 当前为两级矩形局部补丁，非完整挂点通量守恒四叉树 |
| AMReX Tutorials | https://github.com/AMReX-Codes/amrex-tutorials | 教程说明 | 粗细界面 ghost-cell 边界插值与多级补丁 | 补丁边界当前采用单向粗→细时间插值，未做双向回流校正（refluxing） |

## 3. 实测结果摘要（V1）
- **矩形解析验证**：$N=17 \to 33 \to 65$ 时显式 FDM 的 $L_\infty$ 误差为 `8.73e-4 → 2.17e-4 → 5.42e-5`（收敛阶 2.00）；Rannacher CN-ADI 仅用 52 步达到 `4.34e-5`（vs 显式 256 步）。
- **L 形散热片基准（对照 97×97 显式参考解，Peak=1.2020，6721 DoFs）**：
  - `uniform_33x33_cn_adi`：`10.5%` DoFs，峰值误差 `1.84%`。
  - `uniform_49x49_cn_adi`：`24.3%` DoFs，峰值误差 `0.63%`。
  - `adaptive_33_to_97`（阈值 `0.18`）：`44.3%` DoFs，峰值误差 **`0.30%`**。
- **研究结论标签**：**仅部分获得支持（峰值误差 0.30% 优于 1% 目标，但当前阈值 0.18 下 DoF 占比 44.3% 超过原设 35% 阈值，将在 V2 进行阈值扫描与粗细边界敏感性分析）**。

## 4. 运行与复现
```bash
python3 src/heat_solver.py --out evidence/heat_benchmark.json
python3 -m unittest tests/test_heat.py -v
```
