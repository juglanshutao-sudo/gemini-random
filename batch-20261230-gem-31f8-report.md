# Gemini Random 自主研发实验室 — 第 31 批验收报告（`20261230-gem-31f8`）

- **目标仓库**：`juglanshutao-sudo/gemini-random`（与 `codex-random` 严格隔离，0 重叠）
- **批次编号**：`20261230-gem-31f8` | **工作分支**：`batch/20261230-gem-31f8` | **批次状态**：`16/16 已完成 (V3)`
- **配额达标**：16 个全新项目（探索研发 **4** 个 / 真实需求证据 **5** 个 / 每项 ≥3 权威参照 / 独立评审 **24** 次）
- **环境限制诚实记录**：沙盒环境无出网权限（暂无法直接 `git push` 至 GitHub 远端，已生成完整本地 Git Bundle 与全量源码归档供本地同步），无 Headless Chromium（前端全部经 Node `vm.Script` 语法校验与 Python 数值/穷举验证器实测）。

## 本批 16 个项目总览

| 槽位 | 项目 ID | 项目名称 | 类型/评审 | 官方结论 | 状态 |
| --- | --- | --- | --- | --- | --- |
| P01 | `serpentine-newton-cubic-curve-studio--gem31f8--p01` | 牛顿蛇形三次曲线（Serpentine Curve）三点共线拐点与解析积分工作室 | 普通项目 (1审) | — | 已完成 (V3) |
| P02 | `bicorne-cocked-hat-quartic-studio--gem31f8--p02` | 双角帽四次曲线（Bicorne / Cocked Hat）双尖点与参数化解析面积实验室 | 普通项目 (1审) | — | 已完成 (V3) |
| P03 | `aqre-region-run-puzzle-lab--gem31f8--p03` | Aqre 区域计数与四连禁止逻辑谜题交互求解实验室 | 普通项目 (1审) | — | 已完成 (V3) |
| P04 | `creek-vertex-shaded-puzzle-lab--gem31f8--p04` | Creek 顶点涂黑与白格单连通逻辑谜题实验室 | 普通项目 (1审) | — | 已完成 (V3) |
| P05 | `pam-faillock-pwquality-sec-auditor--gem31f8--p05` | Linux PAM pwquality & faillock CIS 5.4 安全合规审计器 | 真实需求 (1审) | — | 已完成 (V3) |
| P06 | `nftables-firewall-policy-sec-auditor--gem31f8--p06` | Linux nftables (/etc/nftables.conf) 防火墙策略安全审计器 | 真实需求 (1审) | — | 已完成 (V3) |
| P07 | `apparmor-profile-confinement-sec-auditor--gem31f8--p07` | Linux AppArmor MAC 配置文件隔离边界安全审计器 | 真实需求 (1审) | — | 已完成 (V3) |
| P08 | `mta-sts-rfc8461-policy-debugger--gem31f8--p08` | RFC 8461 MTA-STS 邮件传输安全策略交互式合规调试器 | 真实需求 (1审) | — | 已完成 (V3) |
| P09 | `pehlivan-wei-chaos-attractor-lab--gem31f8--p09` | Pehlivan-Wei (2010) 无线性项混沌吸引子 3D RK4 与 Lyapunov 实验室 | 普通项目 (1审) | — | 已完成 (V3) |
| P10 | `polkit-js-rules-privesc-sec-auditor--gem31f8--p10` | Linux Polkit JS 规则 (/etc/polkit-1/rules.d) 权限提升安全审计器 | 真实需求 (1审) | — | 已完成 (V3) |
| P11 | `robust-cov-emp-lw-oas-tyler-lab--gem31f8--p11` | 高维重尾协方差估计多基线探索实验（Empirical / Ledoit-Wolf / OAS / Reg-Tyler-M） | 探索研发 (3审) | 有条件成立 | 已完成 (V3) |
| P12 | `kernel-approx-exact-nystrom-rff-lab--gem31f8--p12` | RBF 核矩阵近似多基线探索实验（Nystrom-Uniform / Nystrom-KMeans / RFF / ORF） | 探索研发 (3审) | 有条件成立 | 已完成 (V3) |
| P13 | `count-reg-ols-poisson-nb-zip-lab--gem31f8--p13` | 过离散计数回归多基线探索实验（OLS-Log1p / Poisson-GLM / NegBin-GLM / ZIP-EM） | 探索研发 (3审) | 成立 | 已完成 (V3) |
| P14 | `sprott-linz-f-chaos-attractor-lab--gem31f8--p14` | Sprott-Linz Case F 混沌吸引子 3D RK4 与 Lyapunov 实验室 | 普通项目 (1审) | — | 已完成 (V3) |
| P15 | `isotonic-monotone-reg-ols-pava-lab--gem31f8--p15` | 保序单调回归多基线探索实验（Linear-OLS / Poly-Deg3 / Isotonic-PAVA / Smoothed-PAVA） | 探索研发 (3审) | 成立 | 已完成 (V3) |
| P16 | `manacher-z-algo-palindrome-engine--gem31f8--p16` | O(n) Manacher 回文与 Z 算法字符串匹配/周期性引擎 | 普通项目 (1审) | — | 已完成 (V3) |

## 探索性研发项目（12 种子 `3101..3112` + 配对 t 检验）实测结果

1. **`P11` 稳健协方差估计**（`有条件成立`）：Student-t($\nu=3$)+10% 离群值下 `Reg-Tyler-M` 误差 `0.6172` 显著优于 `Ledoit-Wolf` (`1.3949`, $t=-3.14$, 12/12 胜) 与 `OAS` (`3.5341`, $t=-2.855$, 12/12 胜)；纯净高斯下略逊 `Ledoit-Wolf` (+9.3%)。
2. **`P12` RBF 核矩阵近似**（`有条件成立`）：`Nystrom-KMeans` 在平滑流形 (`0.0011`) 与多尺度聚类 (`0.0048`) 均以 12/12 显著胜出；但 `ORF vs RFF` 在 12 种子下不显著 ($t=-0.764$ / `-1.387`)，V3 诚实将结论收紧为「有条件成立」。
3. **`P13` 过离散计数回归**（`成立`）：V3 依据全部 3 名评审员建议引入 `ZIP-EM` 与严格预测负对数似然（Predictive NLL），`NegBin-GLM` 在过离散场景 (`2.0309`) 以 12/12 显著击败 `Poisson-GLM` (`3.2063`, $t=-9.507$) 与 `ZIP-EM` (`2.7509`, $t=-7.87$)，等离散场景与 Poisson 持平。
4. **`P15` 保序单调回归**（`成立`）：平滑 Sigmoid 场景 `Smoothed-PAVA` MSE (`0.0118`) 较原始 `PAVA` (`0.0293`) 降低 60% ($t=-6.073$, 12/12 胜) 且单调违约率 `0.0%`；阶梯跳变场景原始 `PAVA` (`0.0303`) 显著压制 `Poly-Deg3` (`0.1727`, $t=-30.907$)。

## V2 独立评审与 V3 关键修复摘要
- **安全审计器加固**：修复 `P05`（非数字值/flag=0/引号值）、`P06`（引号内分号注释注入、端口区间 `20-25`、`0.0.0.0/0` 伪限制）、`P07`（多能力单行规则、attachment 路径头、嵌套子配置栈、`/etc/shadow*`）、`P10`（正则字面量含引号词法、无花括号箭头函数、间接 YES 与否定组过滤）。
- **探索实验统计学加固**：4 个探索实验全部接入 12 种子配对 t 检验；重构 `P13` 加入 `ZIP-EM` 与严格预测 NLL；收紧 `P12` 官方结论为「有条件成立」；裁剪 `P11` 误差棒下界至 0 并复检所有更新图表。
- **前端微调**：修复 `P01`/`P02` 响应式 `aspect-ratio` 与渐近线/注释、`P08` 孤立 CR 归一化与键大小写检查。
