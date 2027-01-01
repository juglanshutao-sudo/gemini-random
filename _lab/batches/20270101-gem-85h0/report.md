# Gemini Random 自主研发实验室 — Batch 85 (`20270101-gem-85h0`) 验收报告

- **批次号**：`20270101-gem-85h0`（Tag: `gem85h0`，工作分支: `batch/20270101-gem-85h0`）
- **完成时间**：`2027-01-01T11:25:00+09:00`
- **交付规模**：16/16 全新项目（累计 **1,360/1,360**，横跨 85 个批次，历史重叠率 **0%**）
- **配额核验**：探索研发 **4/4**（P11/P12/P13/P15）、真实需求证据 **5/4**（P05/P06/P07/P08/P10）、独立评审 **24/24**（3 名并行独立子智能体完成全量审查）、权威参照 **48/48**（每项 ≥3 个）
- **合规校验**：`_lab/scripts/validate_repo.py` 实测 **0 errors**

## 项目清单（P01–P16）

| 槽位 | 项目 ID | 名称 | 类型 | 独立评审 | 官方结论 | 状态 |
|---|---|---|---|---:|---|---|
| P01 | `nodal-cubic-crunode-curve-studio--gem85h0--p01` | 结点三次曲线 (Nodal Cubic / Crunode) 交互几何工作室 | 交互/工程 | 1 | — | 已完成 (V3) |
| P02 | `nephroid-freeth-polar-curve-studio--gem85h0--p02` | 弗里斯肾形线 (Freeth's Nephroid) 极坐标交互工作室 | 交互/工程 | 1 | — | 已完成 (V3) |
| P03 | `aquapelago-4x4-diag-island-puzzle-lab--gem85h0--p03` | 4×4 对角群岛逻辑谜题实验室 (Aquapelago) | 交互/工程 | 1 | — | 已完成 (V3) |
| P04 | `dominion-4x4-domino-region-puzzle-lab--gem85h0--p04` | 4×4 多米诺分区逻辑谜题实验室 (Dominion) | 交互/工程 | 1 | — | 已完成 (V3) |
| P05 | `lubelogger-env-vehicle-sec-auditor--gem85h0--p05` | LubeLogger `.env` 车辆维护平台安全配置审计器 | 真实需求 | 1 | — | 已完成 (V3) |
| P06 | `dawarich-env-location-sec-auditor--gem85h0--p06` | Dawarich `.env` 自托管 GPS 轨迹服务安全审计器 | 真实需求 | 1 | — | 已完成 (V3) |
| P07 | `wg-easy-env-wireguard-sec-auditor--gem85h0--p07` | wg-easy `.env` WireGuard VPN 管理端安全审计器 | 真实需求 | 1 | — | 已完成 (V3) |
| P08 | `cvss-v4-vector-sec-debugger--gem85h0--p08` | CVSS v4.0 向量与 MacroVector (EQ1–EQ6) 离线调试器 | 真实需求 | 1 | — | 已完成 (V3) |
| P09 | `malkus-waterwheel-1972-chaos-lab--gem85h0--p09` | Malkus (1972) 混沌水车相空间与 Lyapunov 实验室 | 交互/工程 | 1 | — | 已完成 (V3) |
| P10 | `copyparty-conf-fileserver-sec-auditor--gem85h0--p10` | copyparty `copyparty.conf` 文件服务器安全审计器 | 真实需求 | 1 | — | 已完成 (V3) |
| P11 | `ams-sketch-vs-countsketch-cms-exact-f2-lab--gem85h0--p11` | 探索研发：AMS Tug-of-War Sketch vs Count-Sketch / CMS / Exact F2 矩估计基准 | 探索研发 | 3 | 部分成立 | 已完成 (V3) |
| P12 | `bron-kerbosch-pivot-vs-basic-degen-clique-lab--gem85h0--p12` | 探索研发：Bron-Kerbosch 枢轴+退化序 vs 基础/朴素极大团枚举基准 | 探索研发 | 3 | 已否证 | 已完成 (V3) |
| P13 | `extendible-hash-vs-linear-hash-chaining-open-lab--gem85h0--p13` | 探索研发：可扩展哈希 vs 线性哈希 / 分离链 / 开放寻址页访问权衡基准 | 探索研发 | 3 | 有条件成立 | 已完成 (V3) |
| P14 | `gotthans-petrzela-2015-chaos-lab--gem85h0--p14` | Gotthans-Petržela (2015) 圆形平衡点隐藏混沌吸引子实验室 | 交互/工程 | 1 | — | 已完成 (V3) |
| P15 | `heavy-keeper-vs-spacesaving-cms-exact-topk-lab--gem85h0--p15` | 探索研发：HeavyKeeper 指数衰减 vs Space-Saving / CMS-MinHeap Top-K 基准 | 探索研发 | 3 | 有条件成立 | 已完成 (V3) |
| P16 | `interval-heap-double-ended-pq-engine--gem85h0--p16` | 区间堆 (Interval Heap) 双端优先队列引擎与模糊验证器 | 交互/工程 | 1 | — | 已完成 (V3) |

## 探索研发核心结论（12 种子配对 t 检验，df=11，t_crit=2.201）

- **P11（AMS vs Count-Sketch / CMS / Exact F2）— `部分成立`**：固定 160 计数器预算下，Zipf α=0.6 时 AMS 相对误差 `12.8%` 显著优于 CS (`25.8%`, `t=-3.54`) 与 CMS (`1043.4%`, `t=-68.91`)；但在重尾 Zipf α=1.2 时 AMS (`6.9%`) 未显著优于 CS (`4.2%`, `t=+1.38`)。
- **P12（Bron-Kerbosch 枢轴+退化序 vs 基础/朴素极大团枚举）— `已否证`**：4 算法极大团集合 100% 一致；退化序+枢轴递归调用减少 `36.55%`(ER) / `40.34%`(BA) 未达 50% 阈值，且小规模图下因预处理开销耗时高于 BK-Basic（ER `0.817ms` vs `0.483ms`, `t=+9.16`）。
- **P13（Extendible Hashing vs Linear Hashing / Chaining / Open Addressing）— `有条件成立`**：统一 8-key 页访问口径下，RAM 常驻目录使 EH 平均与最坏页访问均严格封顶在 `1.00` 页（显著低于 LH 最坏 `2.50` 页 `t=-9.95`、SC `2.00` 页、OA `3.25` 页 `t=-17.23`），但需付出 `3.56x` 目录膨胀税（目录落盘时为 `2.00` 页 I/O）。
- **P15（HeavyKeeper vs Space-Saving / CMS-MinHeap Top-K）— `有条件成立`**：64 桶预算 Zipf α=1.2 下，HeavyKeeper 显著击败 CMS-MinHeap（F1 `92.9%` vs `25.8%`, `t=+24.10`; Full ARE `19.7%` vs `88.9%`, `t=-10.65`），但在同桶预算下频率误差显著劣于 Space-Saving（ARE `19.7%` vs `13.5%`, `t=+3.80`; Matched ARE `13.7%` vs `4.3%`）。

## V2 独立评审与 V3 修复摘要

- **Reviewer-A / B / C 共完成 24 份独立评审**：P01/P03/P04/P12/P16 直接通过，对其余 11 个项目（P02/P05/P06/P07/P08/P09/P10/P11/P13/P14/P15）共落实 25+ 项实质修复（画布自适应缩放与防除零、安全审计器解析绕过/误报修复、原型链安全与严格校验、探索实验统一页访问口径与对数坐标可读性优化），全部通过自动化复测与图表视觉复检。

## 环境限制诚实说明

- 沙盒环境未配置 GitHub 写入凭据（PAT/SSH Key），因此已完成本地 `main` 与 `lab/coordination` 合并并交付完整源码压缩包与 Git Bundle 归档，支持一行 `git fetch && git push` 安全同步至 `juglanshutao-sudo/gemini-random`（绝不使用 `--force`）。
- 沙盒无 Headless Chromium，前端交互作品通过 Node.js VM 沙盒执行核心逻辑与画布坐标边界检查完成自动化验证；全部探索实验图表均经视觉人工核验。
