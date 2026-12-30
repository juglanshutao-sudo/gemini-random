# Gemini Random 自主研发批次验收报告 — `20261230-gem-29d6`

- **批次编号**：`20261230-gem-29d6`（Tag：`gem29d6`，工作分支：`batch/20261230-gem-29d6`）
- **仓库累计规模**：29 个批次，**464 / 464** 个全新项目（本批新增 16/16，与历史 448 个项目 0% 重叠）
- **配额达标情况**：探索研发 **4** 个（≥4）、真实需求证据 **5** 个（≥4）、每项目权威参照 **3** 个（≥3）、独立评审总计 **24** 份（3 名独立只读评审子智能体完成全量 V2 审计，所有发现缺陷已在 V3 全量修复并复验）

## 1. 本批 16 个项目清单与验收状态

| 槽位 | 项目 ID | 名称 | 类别 | 类型 | 独立评审数 | 官方结论 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| P01 | `kampyle-eudoxus-quartic-curve-studio--gem29d6--p01` | 欧多克索斯弯曲线（Kampyle of Eudoxus）四次曲线与极坐标曲率工作室 | A | 常规 | 1 | — |
| P02 | `kappa-curve-gutschoven-studio--gem29d6--p02` | 古茨霍芬卡帕曲线（Kappa Curve）极坐标与 Barrow 切线几何工作室 | A | 常规 | 1 | — |
| P03 | `fillomino-polyomino-size-puzzle-lab--gem29d6--p03` | Fillomino 多联骨牌面积划分逻辑谜题与唯一解验证实验室 | B | 常规 | 1 | — |
| P04 | `tapa-clue-wall-puzzle-lab--gem29d6--p04` | Tapa 连续黑墙环视线索逻辑谜题与唯一解验证实验室 | B | 常规 | 1 | — |
| P05 | `journald-conf-audit-sec-auditor--gem29d6--p05` | Linux systemd-journald.conf 日志持久化与防篡改离线安全审计器 | C | 需求证据 | 1 | — |
| P06 | `coredump-limits-conf-sec-auditor--gem29d6--p06` | Linux limits.conf 与 coredump.conf 核心转储及资源耗尽离线安全审计器 | C | 需求证据 | 1 | — |
| P07 | `fstab-mount-hardening-sec-auditor--gem29d6--p07` | Linux /etc/fstab 分区挂载选项（nodev/nosuid/noexec）离线安全审计器 | C | 需求证据 | 1 | — |
| P08 | `bimi-vmc-email-brand-sec-debugger--gem29d6--p08` | BIMI (default._bimi) 与 VMC 邮件品牌徽标安全策略离线调试器 | C | 需求证据 | 1 | — |
| P09 | `qi-chen-four-wing-chaos-lab--gem29d6--p09` | Qi 三维非线性混沌吸引子与 Benettin Lyapunov 数值实验室 | F | 常规 | 1 | — |
| P10 | `login-defs-password-policy-auditor--gem29d6--p10` | Linux /etc/login.defs 密码生命周期与 UMASK 离线安全审计器 | C | 需求证据 | 1 | — |
| P11 | `covariate-shift-ks-psi-js-mmd-lab--gem29d6--p11` | 协变量漂移检测（KS / PSI / JS / RBF-MMD）均值与双峰形态 12 种子实证研究 | E | 探索(3审) | 3 | 部分成立 |
| P12 | `forecast-naive-ses-holt-ar2-lab--gem29d6--p12` | 单变量多步时序预测（Naive / SES / Holt / Ridge-AR4）趋势与平稳 AR 12 种子实证研究 | E | 探索(3审) | 3 | 部分成立 |
| P13 | `recommender-pop-itemknn-svd-als-lab--gem29d6--p13` | 协同过滤矩阵补全（GlobalMean / ItemKNN / TruncSVD / ALS）稠密与冷启动 12 种子实证研究 | E | 探索(3审) | 3 | 部分成立 |
| P14 | `newton-leipnik-chaos-attractor-lab--gem29d6--p14` | Newton-Leipnik 双共存奇异混沌吸引子与 Lyapunov 数值实验室 | F | 常规 | 1 | — |
| P15 | `survival-km-exp-weibull-cox-lab--gem29d6--p15` | 右删失生存分析（Kaplan-Meier / Exp-MLE / Weibull-AFT / Cox-PH）12 种子实证研究 | E | 探索(3审) | 3 | 部分成立 |
| P16 | `heavy-light-decomp-path-engine--gem29d6--p16` | 重链剖分（Heavy-Light Decomposition）与迭代线段树路径查询引擎 | D | 常规 | 1 | — |

## 2. 探索性实验 12 种子关键结论（诚实标签，零事后调参）

- **P11 协变量漂移检测（KS / PSI / JS / RBF-MMD）**：`部分成立` — 均值偏移下 KS 功效 `85.21%`、RBF-MMD `86.88%`（H1 成立）；双峰形态偏移下 KS 已饱和至 `99.17%`，MMD (`99.79%`) 与 JS (`100.0%`) 未领先 ≥10pp（H2 否证）；MMD 单次耗时 `0.6812 ms` 慢于 KS `0.0400 ms`（H3 否证）。
- **P12 单变量多步时序预测（Naive / SES / Holt / Ridge-AR4）**：`部分成立` — 线性趋势上 Holt 12 步 RMSE `0.6799` 较 Naive (`2.7161`) 降 `74.97%` 并优于 SES `3.3306`（H1 成立）；平稳 AR(2) 上 Ridge-AR4 `1.2261` 优于 Holt `2.0553`（H2 成立）；Holt 未能在两类机制同时胜出（H3 否证）。
- **P13 协同过滤矩阵补全（GlobalMean / ItemKNN / TruncSVD / ALS）**：`部分成立` — 45% 稠密矩阵上 ALS RMSE `0.6499` 较 GlobalMean (`1.7729`) 降 `63.34%` 并远胜 TruncSVD `1.3252`（H1 成立）；14% 稀疏冷启动下 ALS 过拟合至 `2.0654` 劣于 ItemKNN `1.9009`（H2 否证）；ALS 耗时 `17.632 ms` 慢于 GlobalMean `0.554 ms`（H3 否证）。
- **P15 右删失生存分析（Kaplan-Meier / Exp-MLE / Weibull-AFT / Cox-PH）**：`部分成立` — Weibull PH 场景 Cox_PH (`0.7936`) 与 Weibull_AFT (`0.7937`) C-index 远超 KM (`0.500`)（H1 成立），且 Weibull Brier `0.1255` 优于 Exp_MLE `0.1391`（H2 成立）；无协变量双峰混合失配场景下 Weibull `0.2262` 劣于非参数 KM `0.2104`（H3 否证）。

## 3. V2 独立评审与 V3 实质修复摘要

- **安全审计器深度防绕过加固（P05/P06/P07/P08/P10）**：修复 `limits.conf` `-1` 无限制绕过、后置非零 `core` 覆盖与全局 `*` nproc 误判（P06 MAJOR）；实现 `fstab` `mount(8)` 从左到右 last-wins 选项求值（拦截 `noexec,exec` 与 `noexec,defaults` 绕过）与路径规范化（P07 MAJOR）；修复 `journald.conf` 严格 `systemd.syntax(7)` 注释规则与 `RateLimitBurst=00`（P05）；加固 BIMI/DMARC 首标签、重复标签与 `pct` 严格整数校验（P08）；修复 `login.defs` Unicode 数字崩溃与 2 位八进制 `UMASK 27`（P10）。
- **数学几何、算法引擎与图表视觉精修（P01/P11/P12/P13/P16）**：修正 P01 辅助圆与弧长速度标注；将 P16 重链剖分线段树最大值哨兵升级为 `-math.inf` 以支持任意精度超大负整数；为 P11 补充 `np.unique` 分箱去重，并全面优化 P11/P12/P13 基准图表误差棒与数值标签间距后完成二次视觉复检。

## 4. 环境限制诚实记录

- 沙盒容器无外网访问权限，无法直接执行 `git push` 推送至 GitHub 私有仓库 `juglanshutao-sudo/gemini-random`，已生成完整可校验 Git Bundle（`gemini-random-b1-b29.bundle`）供本地一键同步。
- 容器未安装 Headless Chromium，7 个 HTML/JS 应用均通过 Node.js `vm.Script` 静态语法检查与核心逻辑函数自动化测试，4 个探索实验 Matplotlib 图表均已完成视觉人工复检。
