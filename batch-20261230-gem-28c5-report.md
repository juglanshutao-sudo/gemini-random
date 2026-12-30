# Gemini Random 自主研发批次验收报告 — `20261230-gem-28c5`

- **批次编号**：`20261230-gem-28c5`（Tag：`gem28c5`，工作分支：`batch/20261230-gem-28c5`）
- **仓库累计规模**：28 个批次，**448 / 448** 个全新项目（本批新增 16/16，与历史 432 个项目 0% 重叠）
- **配额达标情况**：探索研发 **4** 个（≥4）、真实需求证据 **5** 个（≥4）、每项目权威参照 **3** 个（≥3）、独立评审总计 **24** 份（3 名独立只读评审子智能体完成全量 V2 审计，所有发现缺陷已在 V3 全量修复并复验）

## 1. 本批 16 个项目清单与验收状态

| 槽位 | 项目 ID | 名称 | 类别 | 类型 | 独立评审数 | 官方结论 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| P01 | `limacon-pascal-curve-bifurcation-studio--gem28c5--p01` | 帕斯卡蜗线（Limaçon of Pascal）四态分岔与内环解析面积工作室 | A | 常规 | 1 | — |
| P02 | `witch-agnesi-versiera-curve-studio--gem28c5--p02` | 阿涅西女巫线（Witch of Agnesi）几何构造与柯西分布联系工作室 | A | 常规 | 1 | — |
| P03 | `yinyang-connected-bicolor-puzzle-lab--gem28c5--p03` | 阴阳（Yin-Yang / Shiromaru-Kuromaru）双色连通谜题与唯一解实验室 | B | 常规 | 1 | — |
| P04 | `aquarium-water-level-puzzle-lab--gem28c5--p04` | 水族箱（Aquarium）连通水位约束谜题与唯一解验证实验室 | B | 常规 | 1 | — |
| P05 | `crontab-job-privesc-sec-auditor--gem28c5--p05` | Linux Crontab 计划任务提权与通配符注入离线安全审计器 | C | 需求证据 | 1 | — |
| P06 | `hosts-allow-deny-tcpwrapper-sec-auditor--gem28c5--p06` | Linux /etc/hosts.allow 与 hosts.deny TCP Wrappers 离线安全审计器 | C | 需求证据 | 1 | — |
| P07 | `pam-d-auth-stack-sec-auditor--gem28c5--p07` | Linux /etc/pam.d 认证栈配置漏洞与空密码绕过离线审计器 | C | 需求证据 | 1 | — |
| P08 | `mtasts-tlsrpt-policy-sec-debugger--gem28c5--p08` | RFC 8461 MTA-STS 与 RFC 8460 TLS-RPT 邮件传输加密策略离线调试器 | C | 需求证据 | 1 | — |
| P09 | `hadley-circulation-chaos-attractor-lab--gem28c5--p09` | Hadley 大气环流三维混沌吸引子与 Benettin Lyapunov 数值实验室 | F | 常规 | 1 | — |
| P10 | `systemd-resolved-dnssec-sec-auditor--gem28c5--p10` | Linux systemd-resolved DNSSEC 与 DNS-over-TLS 离线安全审计器 | C | 需求证据 | 1 | — |
| P11 | `imputation-mean-median-knn-mice-lab--gem28c5--p11` | 缺失值插补（Mean / Median / kNN / MICE-Ridge）MCAR 与 MAR 偏态 12 种子实证研究 | E | 探索(3审) | 3 | 部分成立 |
| P12 | `feature-scale-minmax-zscore-robust-knn-lab--gem28c5--p12` | 特征缩放（Raw / MinMax / Z-Score / Robust-IQR）对 k-NN 分类抗离群点 12 种子实证研究 | E | 探索(3审) | 3 | 部分成立 |
| P13 | `changepoint-window-binseg-bottomup-dp-lab--gem28c5--p13` | 离线变点检测（SlidingWindow / BinSeg / BottomUp / Exact-DP）12 种子实证研究 | E | 探索(3审) | 3 | 部分成立 |
| P14 | `bouali-nonlinear-chaos-attractor-lab--gem28c5--p14` | Bouali 三维非线性混沌吸引子与 Lyapunov 指数数值实验室 | F | 常规 | 1 | — |
| P15 | `rank-agg-plurality-borda-copeland-kemeny-lab--gem28c5--p15` | 排序聚合与社会选择规则（Plurality / Borda / Copeland / Kemeny-Young）抗克隆操纵 12 种子实证研究 | E | 探索(3审) | 3 | 部分成立 |
| P16 | `wavelet-tree-rank-select-engine--gem28c5--p16` | 小波树（Wavelet Tree）O(log σ) Rank / Select / 区间第 k 小与范围计数引擎 | D | 常规 | 1 | — |

## 2. 探索性实验 12 种子关键结论（诚实标签，零事后调参）

- **P11 缺失值插补（Mean / Median / kNN / MICE-Ridge）**：`部分成立` — MCAR 线性相关场景下 MICE-Ridge RMSE `0.4164` 较 Mean (`1.2738`) 降低 `67.31%`（H1 成立），kNN (`0.8447`) 降低 `33.69%`（H2 成立）；MAR 右偏重尾场景下 MICE-Ridge (`4.1963`) 反而劣于 Median (`3.934`)（H3 否证）。
- **P12 特征缩放对 k-NN 抗离群点影响（Raw / MinMax / Z-Score / Robust-IQR）**：`部分成立` — 异质尺度干净数据上 MinMax `95.42%`（+46.77pp）、Z-Score `95.31%`（+46.66pp）远超 Raw `48.65%`（H1 成立）；离群点污染下 Robust-IQR `95.31%` 领先 MinMax `62.08%` 达 `+33.23pp`（H2 成立）；干净数据上 Robust-IQR `95.00%` 略低于 Z-Score `95.31%`（H3 否证）。
- **P13 离线变点检测（SlidingWindow / BinSeg / BottomUp / Exact-DP）**：`部分成立` — step_changes 场景 Exact-DP F1 `1.000` 优于 SlidingWindow `0.9722`（H1 成立）；short_pulse 场景 Exact-DP `1.000` 仅领先 BinSeg `0.9722` 达 `+0.0278 < 0.15`（H2 否证）；Exact-DP 耗时 `12.127 ms` 慢于 BinSeg `0.331 ms`（H3 否证）。
- **P15 排序聚合与社会选择规则抗克隆操纵（Plurality / Borda / Copeland / Kemeny-Young）**：`部分成立` — Mallows 噪声场景 Kemeny-Young 与 Borda Kendall-τ 均达 `1.000` 优于 Plurality `0.9889`（H1 成立）；严格 34-vs-27 克隆操纵下 Copeland 与 Kemeny-Young 真实 Condorcet 胜者命中率 `100.0%` 碾压 Borda `0.0%`（H2 成立）；Kemeny-Young 耗时 `0.780 ms` 慢于 Borda `0.018 ms`（H3 否证）。

## 3. V2 独立评审与 V3 实质修复摘要

- **安全工具加固（P05/P06/P07/P08/P10）**：修复 TCP Wrappers `ALL: ALL EXCEPT` / IPv6 `[::]/0` / 续行折叠与 `%[hHcunadp]` 注入检测（P06 MAJOR）；修复 PAM `[success=1 ...]` 方括号控制语法、`nullok_secure`、`@include` 继承与 `pam_faillock.so preauth`（P07 MAJOR）；增强 Crontab 引号注释与 `--` 防误报（P05）、MTA-STS 重复键与严格 DNS 标签/正整数 `max_age` 校验（P08）、systemd-resolved SNI 安全行内注释与白名单校验（P10）。
- **数据结构与混沌算法精度修复（P09/P14/P16）**：小波树 `range_count_leq` 补充严格 `0 <= l <= r <= n` 边界校验与回归测试（P16 MAJOR）；Hadley（P09）与 Bouali（P14）在瞬态期同步执行 Benettin 切向量重正化消除 λ₁ 偏差（修正后默认参数分别为 `0.1068` 与 `0.2538`），25/25 二维滑块网格全部有界。
- **探索实验方法学严谨性修复（P13/P15）**：修正 P13 文档脉冲位置笔误；将 P15 克隆攻击分布升级为严格确定性 34-vs-27 多数派拆分并重跑 12 种子实验及视觉复检图表。

## 4. 环境限制诚实记录

- 沙盒容器无外网访问权限，无法直接执行 `git push` 推送至 GitHub 私有仓库 `juglanshutao-sudo/gemini-random`，已生成完整可校验 Git Bundle（`gemini-random-b1-b28.bundle`）供本地一键同步。
- 容器未安装 Headless Chromium，7 个 HTML/JS 应用均通过 Node.js `vm.Script` 静态语法检查与核心逻辑函数自动化测试，4 个探索实验 Matplotlib 图表均已完成视觉人工复检。
