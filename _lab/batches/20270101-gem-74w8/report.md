# Gemini Random 自主研发实验室 · 批次 `20270101-gem-74w8` 验收报告

- **批次号**：`20270101-gem-74w8`（标签 `gem74w8`，工作分支 `batch/20270101-gem-74w8`）
- **完成时间**：`2027-01-01T01:05:00+09:00`
- **交付规模**：16/16 全新项目（累计 **1,184/1,184** 个项目，与历史 73 批次 1,168 项目零重叠）
- **配额达标**：探索研发 **4** 个（P11/P12/P13/P15，各 3 名独立评审）、真实需求证据 **5** 个（P05/P06/P07/P08/P10）、本批独立评审 **24** 人次、每项目均含 ≥3 篇权威参照。

## 16 项全新作品总览

| 槽位 | 项目 ID | 作品名称 | 类型 | 独立评审 | 官方结论 |
|---|---|---|---|---:|---|
| P01 | `maclaurin-sectrix-polar-studio--gem74w8--p01` | Maclaurin Sectrix (麦克劳林三等分角线) 极坐标与三等分角几何实验室 | 常规项目 | 1 | — |
| P02 | `galilean-spiral-polar-studio--gem74w8--p02` | Galilean Spiral (伽利略螺线) 极坐标与自由落体轨迹实验室 | 常规项目 | 1 | — |
| P03 | `minarism-4x4-inequality-diff-puzzle-lab--gem74w8--p03` | Minarism 4×4 不等号与差值约束谜题实验室（唯一解验证） | 常规项目 | 1 | — |
| P04 | `tren-4x4-sliding-block-puzzle-lab--gem74w8--p04` | Tren 4×4 滑块轨距逻辑谜题实验室（唯一解验证） | 常规项目 | 1 | — |
| P05 | `silverbullet-env-pkm-sec-auditor--gem74w8--p05` | SilverBullet 自托管 PKM (.env) 离线安全审计器 | 真实需求 | 1 | — |
| P06 | `homebox-env-inventory-sec-auditor--gem74w8--p06` | Homebox 自托管资产清单 (.env) 离线安全审计器 | 真实需求 | 1 | — |
| P07 | `dozzle-env-docker-logs-sec-auditor--gem74w8--p07` | Dozzle 实时 Docker 日志平台 (.env) 离线安全审计器 | 真实需求 | 1 | — |
| P08 | `scim-rfc7643-7644-filter-schema-sec-debugger--gem74w8--p08` | SCIM 2.0 (RFC 7643/7644) 过滤表达式与资源 Schema 离线安全审计器 | 真实需求 | 1 | — |
| P09 | `sprott-case-q-minimal-chaos-lab--gem74w8--p09` | Sprott Case Q 极简三维混沌吸引子与 Benettin λ₁ 实验室 | 常规项目 | 1 | — |
| P10 | `pocket-id-env-oidc-sec-auditor--gem74w8--p10` | Pocket ID 自托管 Passkey OIDC (.env) 离线安全审计器 | 真实需求 | 1 | — |
| P11 | `counting-sort-vs-bucket-radix-quicksort-lab--gem74w8--p11` | Counting Sort vs Bucket / LSD Radix / Quicksort 多值域分布探索实验 | 探索研发 | 3 | 有条件成立 |
| P12 | `simulated-annealing-vs-hillclimb-tabu-random-tsp-lab--gem74w8--p12` | Simulated Annealing vs Hill Climbing / Tabu Search / Random 2-opt TSP 探索实验 | 探索研发 | 3 | 有条件成立 |
| P13 | `multiplicative-weights-vs-ftrl-ftl-uniform-experts-lab--gem74w8--p13` | Multiplicative Weights (Hedge) vs FTRL-L2 / FTL / Uniform 在线专家遗憾探索实验 | 探索研发 | 3 | 部分成立 |
| P14 | `sprott-case-r-minimal-chaos-lab--gem74w8--p14` | Sprott Case R 极简三维混沌吸引子与 Benettin λ₁ 实验室 | 常规项目 | 1 | — |
| P15 | `particle-swarm-vs-de-nelder-mead-random-opt-lab--gem74w8--p15` | Particle Swarm Optimization (PSO) vs DE / Nelder-Mead / Random Search 黑盒优化探索实验 | 探索研发 | 3 | 有条件成立 |
| P16 | `rendezvous-hrw-consistent-hash-engine--gem74w8--p16` | Rendezvous (HRW) 加权一致性哈希与 Top-K 副本路由引擎 | 常规项目 | 1 | — |

## 探索研发核心实证（12 种子，配对 t 检验 df=11, t_crit=2.201）

- **P11 Counting Sort vs Bucket / LSD Radix / Quicksort**（`有条件成立`，2/3 工况胜出）：窄值域 R1（0.476ms vs 0.857/1.366/7.624ms）与偏斜幂律 R2（0.832ms vs 1.363/2.670/8.225ms）全面显著胜出；稀疏大值域 R3（K=500k）下因 O(K) 内存膨胀退化至 12.677ms 反输全部基线。
- **P12 Simulated Annealing vs Hill Climbing / Tabu / Random 2-opt TSP**（`有条件成立`，2/3 工况全胜）：R1 均匀方格（635.29 vs 667.50/734.20/1952.07）与 R3 同心环（571.10 vs 602.11/689.17/1665.57）显著优于全部基线；R2 四岛聚类均值最低（469.19 vs 505.52），但对多重启爬山法未达 p<0.05 显著性（t=-1.778）。
- **P13 Multiplicative Weights (Hedge) vs FTRL-L2 / FTL / Uniform**（`部分成立`，0/3 全胜，1/3 胜 ≥2 基线）：R1/R2 非对抗工况下 FTL 遗憾最低（3.09/4.52）；R3 对抗交替下 FTL 崩塌至 300.02 线性遗憾，MWU（23.46）大幅领先 FTL 与 Uniform，但弱于最优正则化 FTRL-L2（11.52）。
- **P15 Particle Swarm Optimization vs DE / Nelder-Mead / Random Search**（`有条件成立`，2/3 工况全胜）：V3 修复微小均值差舍入误判与 Nelder-Mead 边界截断后，PSO 在 R1 平移球面（t=-3.159/-2.535/-12.841）与 R3 多峰 Rastrigin（3.74 vs 16.64/9.29/30.36）均显著胜出，而在 R2 狭谷 Rosenbrock 显著落后于多重启 Nelder-Mead（1.91 vs 0.20, t=+3.688）。

## 独立评审与 V3 关键修复摘要

- **P08（NEEDS_FIX → 已修复复验）**：修复注入正则字面退格符 `\x08` 导致的 `$ne` 漏检、消除 `"O'Brien"` 误报、补齐 RFC 7644 `valuePath` 与三元组校验、拦截空字符串 `password` 与 `members.$ref` 明文 HTTP（Node VM 5 项回归通过）。
- **P15（NEEDS_FIX → 已修复复验）**：修复 `paired_t_test` 5 位小数舍入导致 `R1_Shifted_Sphere` 显著优势被误判的统计缺陷（`regimes_pso_won_all` 由 1/3 纠正为 2/3）及 Nelder-Mead 箱约束截断，重跑 12 种子并视觉验收图表。
- **P01 / P05 / P06 / P07 / P10 / P11 / P12 / P13 / P14 / P16**：全部落实评审员关于 `.env` 单引号/注释/IPv6/parse_qs `sslmode`、53 位浮点 HRW 映射、`NaN/Inf` 拦截、排序负数校验与图表动态留白等修复项并全部复验通过。
