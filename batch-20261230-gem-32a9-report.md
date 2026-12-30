# Gemini Random 自主研发实验室 — 第 32 批次验收报告（`20261230-gem-32a9`）

- **批次编号**：`20261230-gem-32a9`（标签 `gem32a9`，工作分支 `batch/20261230-gem-32a9`）
- **交付规模**：16 个全新项目（与前 31 批 496 个项目 0% 重叠；累计达 **512/512**）
- **硬配额达标**：探索研发 **4** 个（`P11`/`P12`/`P13`/`P15`，各 3 名独立评审）、真实需求证据 **5** 个（`P05`/`P06`/`P07`/`P08`/`P10`）、每项目 ≥3 真实权威参照、总计 **24 份** 独立只读子智能体评审
- **环境限制诚实说明**：当前沙箱无出站网络（无法直接 `git push` 至 GitHub 远端，已完整保留本地仓库与 Git Bundle 供本地推送），无 Headless Chromium（前端以 Node `vm.Script` 与独立 Python 数值/逻辑验证脚本核验，探索图表以真实视觉检查验收）。

## 项目清单与验收总表

| 槽位 | 项目 ID | 类别 | 探索研发 | 真实需求 | 独立评审 | 官方结论 | 状态 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| P01 | `bifolium-quartic-curve-studio--gem32a9--p01` | A | 否 | 否 | 1 | — | 已完成 (V3) |
| P02 | `bullet-nose-quartic-curve-studio--gem32a9--p02` | A | 否 | 否 | 1 | — | 已完成 (V3) |
| P03 | `chocona-rect-region-puzzle-lab--gem32a9--p03` | B | 否 | 否 | 1 | — | 已完成 (V3) |
| P04 | `nurimisaki-cape-unshaded-puzzle-lab--gem32a9--p04` | B | 否 | 否 | 1 | — | 已完成 (V3) |
| P05 | `nfs-exports-root-squash-sec-auditor--gem32a9--p05` | C | 否 | 是 | 1 | — | 已完成 (V3) |
| P06 | `pgbouncer-ini-auth-tls-sec-auditor--gem32a9--p06` | C | 否 | 是 | 1 | — | 已完成 (V3) |
| P07 | `fluentbit-conf-tls-http-sec-auditor--gem32a9--p07` | C | 否 | 是 | 1 | — | 已完成 (V3) |
| P08 | `dane-tlsa-rfc6698-sec-debugger--gem32a9--p08` | C | 否 | 是 | 1 | — | 已完成 (V3) |
| P09 | `liu-chen-2003-chaos-attractor-lab--gem32a9--p09` | A | 否 | 否 | 1 | — | 已完成 (V3) |
| P10 | `clickhouse-users-xml-sec-auditor--gem32a9--p10` | C | 否 | 是 | 1 | — | 已完成 (V3) |
| P11 | `quant-reg-ols-huber-pinball-lab--gem32a9--p11` | D | 是 | 否 | 3 | 成立 | 已完成 (V3) |
| P12 | `drift-detect-page-hinkley-adwin-lab--gem32a9--p12` | D | 是 | 否 | 3 | 成立 | 已完成 (V3) |
| P13 | `bandit-ucb1-thompson-klucb-lab--gem32a9--p13` | D | 是 | 否 | 3 | 有条件成立 | 已完成 (V3) |
| P14 | `tsucs1-chen-chaos-attractor-lab--gem32a9--p14` | A | 否 | 否 | 1 | — | 已完成 (V3) |
| P15 | `focal-classweight-pr-auc-lab--gem32a9--p15` | D | 是 | 否 | 3 | 成立 | 已完成 (V3) |
| P16 | `eertree-palindromic-tree-engine--gem32a9--p16` | B | 否 | 否 | 1 | — | 已完成 (V3) |

## 探索研发官方结论摘要（12 种子 `3201..3212` 配对 t 检验）

- **P11（分位数与稳健回归）**：`成立` — 异方差偏态噪声下 QR50（t=-6.3744）与 QR90（t=-14.885）均以 12/12 胜率显著优于 OLS，同方差高斯退化仅 0.46%。
- **P12（流式概念漂移检测）**：`成立` — V3 校准 CUSUM 阈值并修正 Fixed-Window-Z 误报重跑窗口后，Page-Hinkley（t=-19.8706）与 ADWIN（t=-16.9525）在渐变漂移上均以 12/12 胜率显著降低延迟且误报率 ≤15%。
- **P13（多臂伯努利老虎机）**：`有条件成立` — CRN 共同随机数下 Thompson 与 KL-UCB 在两类分布均以 12/12 胜率碾压 UCB1，但在窄间隙（Δ=0.04）有限时域 T=2000 下 KL-UCB 探索项偏保守（t=11.5267 弱于 ε-Greedy）。
- **P15（1:20 不平衡分类与概率校准）**：`成立` — V3 采用精确分层划分并增设 Platt-CW 对照组后，Platt-Focal 在两类分布下均以 12/12 胜率显著降低 Brier Score（匹配 Standard-LogReg）且 PR-AUC 无显著退化。

## V2 独立评审关键发现与 V3 实质修复

- **MAJOR 修复**：`P06` 修复 `\btlsv1\b` 对 TLS 1.2/1.3 的正则误报并补齐 `auth_file` 检查；`P08` 改用严格数字正则拒绝 `0x3`/`1.0`/`1e0` 并补强 DNS 标签校验；`P12` 校准 CUSUM 阈值至 16.5、按检测器预热窗修正重跑切片并替换恒真自测；`P15` 改为精确 1:20 分层划分并新增 `Platt-Calibrated-CW` 对照与 `Standard-LogReg` Brier 配对 t 检验。
- **MINOR 修复**：`P04` 统一 1-indexed 坐标；`P05` 实现 NFS 互斥选项 last-wins 覆盖并收敛通配符判断；`P07` 豁免 loopback Host 误报并扩展插件/密钥集合与 `[INPUT]` TLS 校验；`P09`/`P14` 增加前端发散保护并跳过暂态期扰动积分；`P10` 跳过 `remove="1"` 并扩展 `host_regexp` 检查；`P13` 升级为 CRN 共同随机数奖励矩阵；`P16` 移除死属性并增加单字符输入校验。
