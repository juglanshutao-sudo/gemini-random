# Gemini Random 第 75 批（`20270101-gem-75x9`）验收报告

- **批次编号**：`20270101-gem-75x9`（Tag: `gem75x9`，工作分支: `batch/20270101-gem-75x9`）
- **完成时间**：2027-01-01T02:20:00+09:00
- **本批规模**：16 个全新项目（探索研发 **4** 个、真实需求证据 **5** 个、独立评审 **24** 人次）
- **累计里程碑**：75 个批次共 **1,200 / 1,200** 项目（累计探索研发 300 个、真实需求证据 375 个、独立评审 1,800 人次）
- **主题去重**：与前 74 批 1,184 个历史项目 0% 重叠；严格隔离 `juglanshutao-sudo/codex-random`

## 16 个项目清单与验收状态

| 槽位 | 项目 ID | 项目名称 | 类别 | 属性标签 | 独立评审 | 状态 |
|---|---|---|---|---|---:|---|
| P01 | `pedal-ellipse-quartic-curve-studio--gem75x9--p01` | Pedal Curve of an Ellipse (椭圆垂足四次曲线) 交互几何工作室 | A | 标准项目 | 1 | V3 已完成 |
| P02 | `dubins-shortest-path-curvature-studio--gem75x9--p02` | Dubins (1957) 最短有界曲率路径交互工作室 | A | 标准项目 | 1 | V3 已完成 |
| P03 | `killer-4x4-cage-sum-puzzle-lab--gem75x9--p03` | Killer Sudoku 4×4 笼和约束唯一解益智工坊 | B | 标准项目 | 1 | V3 已完成 |
| P04 | `kendoku-4x4-arithmetic-cage-puzzle-lab--gem75x9--p04` | KenDoku / Calcudoku 4×4 算术笼唯一解益智工坊 | B | 标准项目 | 1 | V3 已完成 |
| P05 | `roundcube-config-webmail-sec-auditor--gem75x9--p05` | Roundcube Webmail (config.inc.php) 离线安全配置审计器 | C | 真实需求 | 1 | V3 已完成 |
| P06 | `zammad-env-helpdesk-sec-auditor--gem75x9--p06` | Zammad 自托管工单系统 (.env) 离线安全配置审计器 | C | 真实需求 | 1 | V3 已完成 |
| P07 | `commafeed-env-rss-sec-auditor--gem75x9--p07` | CommaFeed 自托管 RSS 阅读器 (.env / application.properties) 离线安全审计器 | C | 真实需求 | 1 | V3 已完成 |
| P08 | `webfinger-rfc7033-jrd-sec-debugger--gem75x9--p08` | WebFinger (RFC 7033) JRD 响应与 OIDC 发现安全调试器 | C | 真实需求 | 1 | V3 已完成 |
| P09 | `pmsm-smooth-airgap-chaos-lab--gem75x9--p09` | PMSM 均匀气隙永磁同步电机混沌动力学实验室 | A | 标准项目 | 1 | V3 已完成 |
| P10 | `baikal-yaml-caldav-sec-auditor--gem75x9--p10` | Baikal CalDAV/CardDAV (baikal.yaml) 离线安全配置审计器 | C | 真实需求 | 1 | V3 已完成 |
| P11 | `ribbon-filter-vs-bloom-xor-hashset-lab--gem75x9--p11` | Ribbon Filter vs Bloom / Xor-8 / HashSet 静态集合成员测试探索实验 | D | 探索研发(有条件成立) | 3 | V3 已完成 |
| P12 | `bucket-sort-vs-quicksort-mergesort-timsort-lab--gem75x9--p12` | Bucket Sort vs Quicksort / Mergesort / Timsort 分布敏感性探索实验 | D | 探索研发(有条件成立) | 3 | V3 已完成 |
| P13 | `streamvbyte-vs-varint-for-fixed32-codec-lab--gem75x9--p13` | StreamVByte vs LEB128 Varint / FoR-128 / Fixed-32 整数编解码探索实验 | D | 探索研发(有条件成立) | 3 | V3 已完成 |
| P14 | `vallis-elnino-ocean-chaos-lab--gem75x9--p14` | Vallis (1986) 厄尔尼诺海气耦合混沌动力学实验室 | A | 标准项目 | 1 | V3 已完成 |
| P15 | `sor-vs-jacobi-gauss-seidel-cg-poisson-lab--gem75x9--p15` | SOR (ω*) vs Jacobi / Gauss-Seidel / Conjugate Gradient 2D Poisson 探索实验 | D | 探索研发(有条件成立) | 3 | V3 已完成 |
| P16 | `wavl-tree-balanced-bst-engine--gem75x9--p16` | WAVL Tree (弱 AVL 树, Haeupler–Sen–Tarjan 2015) 平衡二叉搜索树引擎 | E | 标准项目 | 1 | V3 已完成 |

## 4 个探索性研发项目（12 种子, df=11, t_crit=2.201）核心结论

1. **P11 Ribbon Filter vs Bloom / Xor-8 / HashSet（有条件成立）**：Ribbon-8 空间开销仅 **8.64 bits/key**，显著低于 Xor-8（9.96 bpk，确定性差值 -1.32 bpk）、Bloom-12（12.00 bpk，-3.36 bpk）与 HashSet（749.15 bpk），保持 0% 假阴性与 0.378% FPR；但纯 Python 标量查询延迟（2.34 µs/q）显著高于 Xor-8（0.65 µs/q, t=+131.06）与 Bloom-12（0.84 µs/q, t=+112.19）。
2. **P12 Bucket Sort vs Quicksort / Mergesort / Timsort（有条件成立）**：均匀分布 U[0,1) 下 Bucket Sort（1.31 ms）显著快于纯 Python Quicksort（2.00 ms, t=-3.54）与 Mergesort（2.31 ms, t=-5.63），慢于 C 实现 Timsort（0.34 ms）；偏斜分布 Beta(0.1,10) 下退化至 40.92 ms（vs Quicksort 1.87 ms, t=+20.28）。
3. **P13 StreamVByte vs LEB128 Varint / FoR-128 / Fixed-32（有条件成立）**：含 2% 离群尖峰的 postings_gaps 分布上，StreamVByte 压缩至 **1.2703 B/int**，显著优于 Fixed-32（4.0002 B/int, t=-11086）和 FoR-128（1.9120 B/int, t=-115.56），且在均匀 uint32 上避开 LEB128 的 5 字节膨胀（4.2465 vs 4.9375 B/int）；但纯 Python 无 SIMD 下 LEB128 在 postings_gaps 体积更小（1.0369 B/int）且标量解码更快（1.27 vs 3.85 ms），均匀分布下 StreamVByte 仍有 +6.2% 控制字节开销。
4. **P15 SOR (ω*) vs Jacobi / Gauss-Seidel / CG（有条件成立）**：SPD 2D Poisson（N=24×24, ω*=1.7773）下 SOR 需 **76.9 次**（3.50 ms），较 GS（872.2 次, t=-2386）和对齐每步残差检查后的 Jacobi（1700.0 次, t=-2183.8）提速 11×–22×，仅略逊于 CG（63.8 次, 1.07 ms）；非对称迎风对流扩散（βh=1.2）下标准 CG 0% 收敛（3000 次发散），而 SOR 仍以 **34.1 次**（1.53 ms）100% 稳定收敛。

## V2 独立评审与 V3 闭环修复记录

本批由 3 名并行独立子智能体评审员完成全部 24 人次独立审阅：
- **目录布局规范化**：将首批位于 `projects/` 下的 9 个项目统一归位至仓库根目录并移除空目录。
- **P02**：修正预设按钮标签为「RSR 远距转弯」以匹配全局最优路径（L=4.7799）。
- **P05**：重构引号感知 PHP 赋值扫描器、支持数组 `smtp_host`、`db_dsnw` 密码 `unquote` 解码并修复 Python `True == 1` 调试开关陷阱（自测 vulnerable=12, hardened=0）。
- **P06**：加强 `REDIS_URL` 密码强度校验、扩展 `NGINX_PORT` 至 `[::]:` 及任意裸端口、补齐未显式开启 Elasticsearch 安全的告警（自测 vulnerable=11, hardened=0）。
- **P08**：收紧 `subject` 为 RFC 3986 URI 正则、强制 OIDC issuer 协议必须为 `https:`。
- **P10**：支持引号标量行内注释、展开 Tab 缩进、扩展 SQLite Webroot 检测路径并将规则唯一编号为 `BK-003B`/`BK-006B`（自测 vulnerable=9, hardened=0）。
- **P11 / P13 / P15**：消除零方差 `-1e9` 哨兵改用 `t_stat: null, deterministic: true`；精确 P13 结论数据与纯 Python Varint 对照；对齐 P15 Jacobi 与 SOR 的每步残差检查口径并重新视觉复验图表。

## 环境限制声明

- 沙盒环境未安装 Headless Chromium，交互 HTML 页面的核心求解与审计逻辑均通过 Node.js VM 实测与人工源码/数值双核验完成；探索实验 Matplotlib 图表均已通过多模态视觉审阅确认清晰无遮挡。
- 沙盒环境未配置 GitHub PAT/SSH 写入凭据，无法直接 `git push` 至 `juglanshutao-sudo/gemini-random`；所有提交已完整合并至本地 `main` 与 `lab/coordination` 分支，并随交付提供完整 Git Bundle 供一键同步。
