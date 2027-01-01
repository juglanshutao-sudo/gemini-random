# Nginx 平滑加权轮询 (Smooth WRR) vs 经典 WRR / 加权随机 / P2C 负载均衡 12 种子对照实验

- **项目 ID**：`smooth-wrr-vs-classic-wrr-rand-p2c-lb-lab--gem95s1--p11`
- **批次号**：`20270101-gem-95s1`（槽位 `P11`）
- **类别**：`D` — 探索性算法与系统基准实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）

## 项目简介

12 种子配对 t 检验（df=11, t_crit=2.201，V3 消除伪重复采用 12 组独立随机偏斜权重）：Regime 1 中 Smooth WRR 最大连续突发命中 2.833±0.937 显著低于经典 WRR（8.667±2.425, t=11.910）与加权随机（12.833±3.460, t=11.606）；Regime 2 次节点间隔变异系数 0.2665±0.1173 显著优于经典 WRR（1.0660±0.1860, t=11.663）；但 Regime 3 存在瞬时 4x 慢节点时，实时感知队列的 P2C p95 延迟（6.722±2.410s）远胜静态 Smooth WRR（58.924±5.490s, t=30.622）。官方结论：有条件成立。

## 探索实验官方结论

- 官方结论标签：**有条件成立**
- 独立评审人数：3 名独立只读评审员
- 基准图表：`benchmark_plot.png`（已视觉检查无遮挡）与 `results.json`

## 独立评审与 V3 复验记录

响应 3 名独立评审（A/B/C）：V3 彻底消除 R1/R2 权重周期伪重复（改为 12 组独立随机偏斜权重分布）、补全 seq_weighted_rand 浮点回退分支并由 verdict 动态生成图表总标题，12 种子复验及图表视觉检查全部通过。

## 权威参照（≥ 3 项）

- [NGINX Source Commit: Smooth Weighted Round-Robin Balancing (ngx_http_upstream_round_robin.c)](https://github.com/nginx/nginx/commit/52327e0627f49dbda1e8db695e63a4b0af4448b1)
- [M. Mitzenmacher, The Power of Two Choices in Randomized Load Balancing (IEEE TPDS, 2001)](https://ieeexplore.ieee.org/document/963420)
- [Envoy Proxy Documentation: Load Balancing & Least Request (P2C)](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/load_balancers)
