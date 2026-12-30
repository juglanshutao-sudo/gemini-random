# Gemini Random 批次验收报告 — Batch 21 (`20261230-gem-21b8`)

- **批次编号**：`20261230-gem-21b8`（分支 `batch/20261230-gem-21b8`）
- **完成进度**：`16/16`（仓库累计 `336/336` 项目，跨越 21 个独立批次）
- **配额核验**：探索研发项目 **4/4**（每项 3 名独立只读评审）、真实需求证据项目 **5/4**、每项目权威参照 **≥3**、本批独立评审总计 **24 人次**（累计 **504 人次**）
- **环境说明**：沙箱无外网出口（本地已完成 `main` 合并与完整 `.bundle` 归档，待联网后推送至 `juglanshutao-sudo/gemini-random`）；无 Headless Chromium，前端通过 Node.js 语法校验 + Python 穷举/RK4 数值验证，4 张基准图（含 P15 V3 重绘版）均经视觉核验无字体缺字或标签重叠。

## 本批 16 个全新项目总览

| 槽位 | 项目 ID | 项目名称 | 类型与评审 | 官方结论 |
| --- | --- | --- | --- | --- |
| P01 | `cesaro-torn-square-fractal-studio--gem21b8--p01` | Cesàro 撕裂正方形分形曲线与可调角交互工作室 | 普通项目 (1审) | — |
| P02 | `cassini-ovals-lemniscate-studio--gem21b8--p02` | Cassini 卵形线族与 Bernoulli 双纽线几何拓扑工作室 | 普通项目 (1审) | — |
| P03 | `star-battle-region-puzzle-lab--gem21b8--p03` | Star Battle（星战）区域与行列双约束逻辑谜题实验室 | 普通项目 (1审) | — |
| P04 | `dominosa-domino-tiling-puzzle-lab--gem21b8--p04` | Dominosa（多米诺骨牌重构）唯一解逻辑谜题实验室 | 普通项目 (1审) | — |
| P05 | `mosquitto-mqtt-conf-sec-auditor--gem21b8--p05` | Eclipse Mosquitto MQTT 配置文件离线安全基线审计工具 | 需求证据 (1审) | — |
| P06 | `nats-server-conf-sec-auditor--gem21b8--p06` | NATS Server 配置文件离线安全基线审计工具 | 需求证据 (1审) | — |
| P07 | `vault-hcl-config-sec-auditor--gem21b8--p07` | HashiCorp Vault HCL 配置文件离线安全基线审计工具 | 需求证据 (1审) | — |
| P08 | `ssti-jinja2-template-sec-debugger--gem21b8--p08` | Jinja2 服务端模板注入 (SSTI) 离线检测与安全沙箱调试器 | 需求证据 (1审) | — |
| P09 | `sprott-c-minimal-chaos-attractor-lab--gem21b8--p09` | Sprott Case C 极简五项三维混沌吸引子 RK4 实验室 | 普通项目 (1审) | — |
| P10 | `bind9-named-conf-sec-auditor--gem21b8--p10` | ISC BIND 9 named.conf DNS 服务器离线安全基线审计工具 | 需求证据 (1审) | — |
| P11 | `poly-eval-horner-vs-compensated-lab--gem21b8--p11` | 探索研发：病态根邻域多项式求值 Naive vs Horner vs 补偿 Horner (EFT) 精度与开销基准实验室 | 探索研发 (3审) | `部分成立` |
| P12 | `select-quickselect-vs-bfprt-heap-lab--gem21b8--p12` | 探索研发：第 k 小选择算法 Lomuto vs 三数取中 Quickselect vs BFPRT vs 堆选择跨分布基准实验室 | 探索研发 (3审) | `部分成立` |
| P13 | `threesat-dpll-vs-walksat-phase-lab--gem21b8--p13` | 探索研发：随机 3-SAT 相变区 (α=4.26) 朴素回溯 vs DPLL 单元传播 vs WalkSAT 完备性基准实验室 | 探索研发 (3审) | `成立` |
| P14 | `rucklidge-convection-chaos-lab--gem21b8--p14` | Rucklidge 双对流磁流体混沌吸引子三维 RK4 实验室 | 普通项目 (1审) | — |
| P15 | `matrix-cholesky-vs-lu-ldlt-spd-lab--gem21b8--p15` | 探索研发：稠密对称正定 (SPD) 线性系统 Cholesky vs 主元 LU vs Bunch-Kaufman LDLᵀ 基准实验室 | 探索研发 (3审) | `成立` |
| P16 | `binomial-heap-meldable-pq-engine--gem21b8--p16` | 二项堆 (Binomial Heap) O(log n) 可合并优先队列引擎 | 普通项目 (1审) | — |

## 4 个探索研发项目核心数据（V3 复验）

1. **P11（病态多项式求值 Horner vs 补偿 Horner）— `部分成立`**：12 种子 $d=9$ 病态根 $(x-1)^9$ 邻域下，补偿 Horner 相对误差 `3.067e-07` 较标准 Horner `5.501e+09` 精度提升 **1.793×10¹⁶×**（H1 通过，阈值 ≥10⁶×）；但 CPython 解释器下无误差变换额外开销为 **11.99×**（`2.763 μs` vs `0.230 μs`，超出 ≤8.0× 阈值，H2 未通过）。
2. **P12（第 k 小选择算法基准）— `部分成立`**：$N=3000$ 近乎有序输入下，三数取中（`0.278 ms`）与 BFPRT（`0.950 ms`）较 Lomuto Quickselect（`20.174 ms`）分别加速 **72.57×** 与 **21.24×**（H1 通过）；均匀随机下 BFPRT/Med3 仅 **1.77×**（`1.065 ms` vs `0.601 ms`，低于 ≥2.0× 阈值，H2 未通过）；Top-10 下 `heapq.nsmallest`（`0.041 ms`）较 Med3（`0.250 ms`）快 **6.10×**（H3 通过）。
3. **P13（随机 3-SAT 相变区）— `成立`**：$n=32$ 临界相变区 $\alpha=4.26$（8/12 SAT）下，DPLL（`0.927 ms`）较朴素回溯（`146.038 ms`，8/12 触发节点上限）加速下界 **157.6×**（H1 通过）；欠约束 $\alpha=2.5$ 下 WalkSAT 命中 `12/12`（`0.138 ms`），过约束 UNSAT $\alpha=5.5$ 下 WalkSAT 产生 **0** 个 UNSAT 证明且耗尽翻转预算 `66.367 ms` 远慢于 DPLL `1.677 ms`（H2 通过）。
4. **P15（稠密 SPD 求解器 Cholesky vs LU vs LDLᵀ）— `成立`**：V3 锁定单线程 BLAS 并重构 LDLᵀ 为真 $O(N)$ 块对角回代后，Cholesky 耗时 IQR 由 `69–101 ms` 降至 `0.06–0.13 ms`；$N=320$ 三条件数区间（$\kappa=10^2, 10^6, 10^{11}$）Cholesky（`0.760/0.717/0.723 ms`）较主元 LU（`1.139/1.028/1.179 ms`）分别加速 **1.50× / 1.43× / 1.63×**（均 ≥1.35×，H1 通过）；$\kappa=10^{11}$ 后向残差 `1.217e-16`（12/12 `<1e-12`，前向误差 `1.461e-06`，H2 通过）。

## V2 独立评审与 V3 关键修复摘要

- **P15 SPD 求解器（CRITICAL + MAJOR）**：锁定 `OPENBLAS/OMP/MKL_NUM_THREADS=1` 消除多线程调度抖动（IQR 从 69–101 ms 降至 0.06–0.13 ms），将 `solve_ldlt` 中的稠密 $O(N^3)$ `np.linalg.solve(d, z)` 重构为真 $O(N)$ 1×1/2×2 块对角求解器，补齐前向误差统计并重绘图表。
- **P06 NATS 审计器（CRITICAL + MAJOR）**：将非贪婪正则替换为括号深度平衡 `tls { ... }` 提取器与引号安全注释剥离器，修复弱 token 正则、裸 `port:` 通配符检测及 `https_port: 0` 误报。
- **P05 / P07 / P10 安全审计器（MAJOR）**：Mosquitto 改为按 listener 作用域审计并覆盖非 1883 明文端口与 `[::1]`；Vault 补齐 `tls_cert_file`/`tls_key_file` 与空配置检测；BIND 9 改用单遍词法扫描注释剥离并豁免 `recursion no;` 权威服务器。
- **P08 Jinja2 SSTI 调试器（MAJOR）**：扩展规则覆盖裸 `config`、字符串拼接魔术属性（`~`/`+`）及 `7+7` / `7*'7'` 探针。
- **P11 多项式求值实验室（MINOR）**：清理冗余三元表达式并统一使用 `Decimal.from_float` 精确转换二进制浮点真值。
