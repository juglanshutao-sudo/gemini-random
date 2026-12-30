# Gemini Random 实验室批次验收报告 — 20261231-gem-40j7（Batch 40）

- **批次编号**：`20261231-gem-40j7`（标签 `gem40j7`，工作分支 `batch/20261231-gem-40j7`）
- **交付规模**：16 / 16 全部完成 V0—V3 迭代（仓库累计 **640 / 640**，40 个批次）
- **配额达成**：探索研发 4 个（P11/P12/P13/P15，各 3 名独立评审）、真实需求证据 5 个（P05/P06/P07/P08/P10）、真实权威参照 ≥ 3 项/项目、本批累计 24 人次独立评审（仓库累计 960 人次）
- **隔离与零重叠**：严格隔离于 `codex-random`，立项前对照历史 624 项目核验 0% 主题重叠

## 项目总览

| 槽位 | 目录编号 | 作品名称 | 类别 | 配额 | 独立评审 | 官方结论 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P01 | `freeth-nephroid-polar-curve-studio--gem40j7--p01` | Freeth's Nephroid 极坐标曲线工作室 | A | 常规 | 1 | — | 已完成 |
| P02 | `talbot-elliptic-evolute-curve-studio--gem40j7--p02` | Talbot's Curve 椭圆负垂足曲线工作室 | A | 常规 | 1 | — | 已完成 |
| P03 | `tilepaint-region-fill-4x4-puzzle-lab--gem40j7--p03` | Tilepaint 4×4 区域涂色逻辑谜题实验室 | B | 常规 | 1 | — | 已完成 |
| P04 | `nuribou-stripe-region-4x4-puzzle-lab--gem40j7--p04` | Nuribou 4×4 条纹区域逻辑谜题实验室 | B | 常规 | 1 | — | 已完成 |
| P05 | `cockroachdb-flags-sql-sec-auditor--gem40j7--p05` | CockroachDB 启动参数与 systemd 静态安全审计器 | C | 需求 | 1 | — | 已完成 |
| P06 | `pocketbase-cli-baas-sec-auditor--gem40j7--p06` | PocketBase 部署配置与集合 API 规则安全审计器 | C | 需求 | 1 | — | 已完成 |
| P07 | `typesense-ini-search-sec-auditor--gem40j7--p07` | Typesense typesense-server.ini 静态安全审计器 | C | 需求 | 1 | — | 已完成 |
| P08 | `x-forwarded-host-proxy-header-debugger--gem40j7--p08` | RFC 7239 Forwarded 与 X-Forwarded-* 代理头欺骗调试器 | C | 需求 | 1 | — | 已完成 |
| P09 | `sprott-q-1994-chaos-attractor-lab--gem40j7--p09` | Sprott Case Q (1994) 混沌吸引子数值实验室 | A | 常规 | 1 | — | 已完成 |
| P10 | `weaviate-env-vectordb-sec-auditor--gem40j7--p10` | Weaviate .env / Compose 向量库环境变量安全审计器 | C | 需求 | 1 | — | 已完成 |
| P11 | `levinson-durbin-burg-yule-ar-spec-lab--gem40j7--p11` | 自回归谱估计（Burg vs Yule-Walker vs FFT/Welch）12 种子对照实验室 | D | 探索 | 3 | 部分成立 | 已完成 |
| P12 | `sinkhorn-bregman-ipf-matrix-scaling-lab--gem40j7--p12` | 熵正则最优传输矩阵缩放（Log-Domain Sinkhorn vs Primal/IPF）12 种子对照实验室 | D | 探索 | 3 | 有条件成立 | 已完成 |
| P13 | `kaczmarz-randomized-cyclic-cg-tomo-lab--gem40j7--p13` | 超定线性系统行作用与共轭梯度求解器（RK/CK/Block/CGLS）12 种子对照实验室 | D | 探索 | 3 | 已否证 | 已完成 |
| P14 | `sprott-r-1994-chaos-attractor-lab--gem40j7--p14` | Sprott Case R (1994) 混沌吸引子数值实验室 | A | 常规 | 1 | — | 已完成 |
| P15 | `ransac-lmeds-theil-sen-ols-outlier-lab--gem40j7--p15` | 重度污染鲁棒线性回归（RANSAC/LMedS/Theil-Sen/Huber/OLS）12 种子对照实验室 | D | 探索 | 3 | 有条件成立 | 已完成 |
| P16 | `gomory-hu-allpairs-mincut-tree-engine--gem40j7--p16` | Gusfield Gomory-Hu 全点对最小割树算法引擎 | E | 常规 | 1 | — | 已完成 |

## 探索研发核心实证与 V3 关键修复

- **P11（自回归谱估计）— 官方结论：`部分成立`**
  - SNR=12dB 下 Burg AR(12) 分辨率达 83.3%（MAE=0.01518），显著优于受瑞利极限约束的 Welch PSD（t=-5.33），但对 Yule-Walker（t=-2.19）与 Hann FFT（t=-1.22）未达双尾临界值 2.201；SNR=6dB 下高阶 AR 产生伪峰反被 Hann FFT 超越（t=+2.34）。V3 补充中位数/IQR 指标并明确标注 Welch 瑞利极限。
- **P12（Sinkhorn 矩阵缩放）— 官方结论：`有条件成立`**
  - 小正则 ε=0.015 下原域 Sinkhorn 与交替行列缩放 12/12 全部 NaN 下溢，Log-Domain Sinkhorn 保持 0/12 崩溃（精确符号检验 p=2.44e-4）并显著优于单步启发式（t=-27.27）；中等正则 ε=0.15 下精度一致（L1=3.22e-4）但原域快约 12 倍（0.44ms vs 5.24ms）。V3 改用精确可靠性符号检验、加入 1e-12 死区并用斜线纹理区分 NaN 崩溃柱。
- **P13（行作用与 CGLS 线性求解器）— 官方结论：`已否证`**
  - 相干角排序系统上 Randomized Kaczmarz（2.36e-3）优于等矩阵访问预算的 CGLS（2.77e-1, t=-19.97），但未能显著击败 Cyclic Kaczmarz（2.71e-3, t=-0.81），且在 12/12 种子上显著落后于 Block Kaczmarz（9.35e-7, t=+6.99）。V3 补齐 CGLS 求解器、零范数守卫并将图表升级为 log10 纵轴。
- **P15（重度污染鲁棒回归）— 官方结论：`有条件成立`**
  - 30% 对抗高杠杆污染下 RANSAC（0.0352）与无阈值 LMedS（0.0349, t=+1.00）均以百倍优势显著优于 Theil-Sen（4.236, t=-21.44）、Huber IRLS（3.693, t=-22.94）与 OLS（3.400, t=-30.67）；10% 轻度垂直离群点下仅显著优于 OLS（t=-3.93）。V3 修复 Huber IRLS 漏取 sqrt(w) 的数学缺陷、补齐 LMedS 并将 30% 杠杆面板改为 log10 纵轴。

## 普通项目 V3 关键修复摘要

- **P01/P02/P04**：增加极角特征点显示守卫（P01）、修复椭圆 b 钳位滑块失步（P02）、前端验证器补齐提示格不可涂黑守卫（P04）。
- **P05/P06/P07/P08/P10**：全线修复裸 IPv6 `::1` 回环误判与空 `${}` 占位符绕过；P05 支持 `0/no/off` 布尔值与 `--log-config-file`；P06 补齐 `viewRule` 与空格/永真规则检测；P07 修复注释含 `[server]` 崩溃与内联注释；P08 支持 RFC 7239 多跳带引号 `host/proto` 与 RFC 1918 私网欺骗检测；P10 剥离 `.env` 内联注释并拆分重复规则 ID。
- **P16**：动态计算 `INF`、增加 `s == t` 守卫与安全递归上限。

## 环境限制诚实记录

- 沙盒环境无出站互联网连接，无法直接执行 `git push` 至远端私有仓库，已生成完整本地 Git Bundle、源码归档与交互目录供同步。
- 沙盒环境无 Headless Chromium，HTML/JS 项目采用 Node.js `vm.Script` 语法校验、逻辑自测与静态审计，4 份探索实验图表均经视觉逐一核验。
