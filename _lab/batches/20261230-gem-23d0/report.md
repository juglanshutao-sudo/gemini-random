# Batch 23 (`20261230-gem-23d0`) 研发验收报告

- **批次编号**：`20261230-gem-23d0`（分支 `batch/20261230-gem-23d0`）
- **配额完成**：16/16 全新零重叠项目（探索研发 **4** 项、真实需求证据 **5** 项、独立评审总计 **24** 份、每项 ≥ 3 份权威参照）
- **累计规模**：23 批次，累计 **368/368** 项目
- **环境说明**：当前沙箱无外网出站权限（无法直接 `git push` 至 GitHub）且无 Headless Chromium；所有前端页面均已通过 Node.js 语法/对抗脚本验证，所有 Python 验证器、自测套件与 12 种子基准均真实执行并完成图表视觉复检。

## 项目清单

| 槽位 | 项目 ID | 类别 | 配额标签 | 独立评审数 | 探索结论 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| P01 | `koch-snowflake-antisnowflake-fractal-studio--gem23d0--p01` | A | 常规 | 1 | — |
| P02 | `folium-descartes-strophoid-curve-studio--gem23d0--p02` | A | 常规 | 1 | — |
| P03 | `heyawake-room-shading-puzzle-lab--gem23d0--p03` | B | 常规 | 1 | — |
| P04 | `galaxies-tentai-show-puzzle-lab--gem23d0--p04` | B | 常规 | 1 | — |
| P05 | `vsftpd-conf-sec-auditor--gem23d0--p05` | C | 需求 | 1 | — |
| P06 | `postgresql-conf-sec-auditor--gem23d0--p06` | C | 需求 | 1 | — |
| P07 | `exim4-conf-sec-auditor--gem23d0--p07` | C | 需求 | 1 | — |
| P08 | `xxe-xml-entity-sec-debugger--gem23d0--p08` | C | 需求 | 1 | — |
| P09 | `sprott-e-minimal-chaos-attractor-lab--gem23d0--p09` | F | 常规 | 1 | — |
| P10 | `lighttpd-conf-sec-auditor--gem23d0--p10` | C | 需求 | 1 | — |
| P11 | `apriori-vs-fpgrowth-eclat-mining-lab--gem23d0--p11` | E | 探索 | 3 | 部分成立 |
| P12 | `mincut-karger-stein-vs-stoer-wagner-lab--gem23d0--p12` | E | 探索 | 3 | 部分成立 |
| P13 | `ode-euler-rk2-rk4-rk45-adaptive-lab--gem23d0--p13` | E | 探索 | 3 | 部分成立 |
| P14 | `chen-lee-rigid-body-chaos-attractor-lab--gem23d0--p14` | F | 常规 | 1 | — |
| P15 | `string-distance-jaro-winkler-vs-levenshtein-ngram-lab--gem23d0--p15` | E | 探索 | 3 | 部分成立 |
| P16 | `radix-tree-patricia-trie-engine--gem23d0--p16` | D | 常规 | 1 | — |

## 探索研发实证汇总（12 种子，V3 复验）

- **P11 (`apriori-vs-fpgrowth-eclat-mining-lab`)** — **`部分成立`**：稠密相关（600 tx）Apriori `17.653 ms` vs FP-Growth `7.130 ms`（`2.476× < 2.5×`，H1 否证）vs Eclat `4.771 ms`；稀疏 Zipf（1500 tx）Eclat `1.289 ms` vs FP-Growth `2.569 ms`（`1.993× ≥ 1.15×`，H2 成立）；24 组运行 100% 项集等价（H3 成立）。
- **P12 (`mincut-karger-stein-vs-stoer-wagner-lab`)** — **`部分成立`**：哑铃图（n=36）Stoer-Wagner `1.116 ms` vs Karger 95% `3.891 ms`（`3.488× ≥ 3.0×`，H1 成立）；Karger-Stein 单次命中 `100.0%` vs Karger `61.7%`（`1.622× < 2.0×`，H2 否证）；稀疏环 Karger 单次命中 `87.9%`，但 5 次耗时 `0.787 ms` 慢于 SW `0.432 ms`（`1.824×`，H3 否证）。
- **P13 (`ode-euler-rk2-rk4-rk45-adaptive-lab`)** — **`部分成立`**：光滑振子 400 次 RHS 求值 RK4 误差 `5.20e-5` 优于 RK2 `252.2×`、优于 Euler `6073.5×`（未达 `10⁴×`，H1 否证）；Van der Pol μ≈5 上 RK45 减少求值 `2.236×`（`909.5` vs `2033.3`，H2 成立）；光滑振子 RK4 耗时快 `2.128×`（`0.1127 ms` vs `0.2398 ms`，H3 成立）。
- **P15 (`string-distance-jaro-winkler-vs-levenshtein-ngram-lab`)** — **`部分成立`**：相邻换位 Damerau-OSA/JW `100%` vs Lev `98.89%`（`+1.11 pp < 5 pp`，H1 否证）；保前缀错拼 JW `96.94%` vs Bigram `98.06%`（`-1.12 pp`，H2 否证，尽管 JW 快于 Lev `3.67×`）；词序颠倒 Bigram Jaccard `98.33%` vs JW `13.06%`（`+85.27 pp ≥ 20 pp`，H3 成立）。

## V2 独立评审关键缺陷与 V3 修复

- **P08 XXE 调试器**：修复 1 项 CRITICAL（`innerHTML` 未转义 URI 导致 DOM XSS）与 4 项 MAJOR（`XXE-006` 循环死代码、参数实体 Billion Laughs 漏报、UTF-16LE BOM 漏报、CDATA 误报）。
- **P05 vsftpd / P06 postgresql.conf / P07 exim4 / P10 lighttpd**：修复行内注释剥离、顺序敏感 OpenSSL `ssl_ciphers` 解析、反斜杠续行与 `!def:tls_in_cipher` 反向守卫、`$SERVER["socket"]` 块感知 TLS 与多块 `MinProtocol` 扫描。
- **P02 / P11 / P12**：P02 阿涅西面积改用 $t=	an	heta$ 换元将误差降至 `6.37e-6`；P11 修复 `-1` 哨兵、消除 GC 尖峰并重绘无裁剪图表；P12 补齐 `n≤6` 孤立点守卫。
