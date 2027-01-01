# Gemini Random 自主研发实验室 — 第 91 批次验收报告（`20270101-gem-91n6`）

- **批次编号**：`20270101-gem-91n6`（标签：`gem91n6`，分支：`batch/20270101-gem-91n6`）
- **完成时间**：`2027-01-01T16:10:00+09:00`
- **配额核验**：16/16 全新项目（与历史 90 批 1,440 项目零重叠）、4 个探索研发项目（P11/P12/P13/P15）、5 个真实需求安全审计项目（P05/P06/P07/P08/P10）、24 人次独立只读子智能体评审（探索项目各 3 名，普通项目各 1 名）、每项目 ≥3 个真实权威参照。
- **环境说明**：沙箱内无 Headless Chromium，前端交互项目通过 Node VM 与 Python 数值/穷举验证器完成逻辑与数学核验，4 张探索实验图表（`benchmark_plot.png`）已通过独立视觉检查确认无遮挡与坐标清晰；沙箱无 GitHub 远程推送凭据，已完成本地 `main` 合并、`lab/coordination` 同步及离线 Git Bundle 打包。

## 一、16 个全新项目交付清单

| 槽位 | 项目目录 | 项目名称 | 类型 | 独立评审 | 官方结论 | 状态 |
|---|---|---|---|---:|---|---|
| P01 | `cycloid-of-ceva-sextic-studio--gem91n6--p01` | 塞瓦摆线六次代数曲线 (Cycloid of Ceva) 极坐标与曲率交互工作室 | 常规研发 | 1 | — | 已完成 (V3) |
| P02 | `tricuspoid-steiner-deltoid-studio--gem91n6--p02` | 施泰纳三尖瓣线 (Steiner Deltoid / Tricuspoid) 滚动圆与四次隐式方程交互工作室 | 常规研发 | 1 | — | 已完成 (V3) |
| P03 | `killersudoku-4x4-cage-sum-puzzle-lab--gem91n6--p03` | 杀手数独 4×4 (Killer Sudoku) 虚线笼和逻辑谜题交互实验室 | 常规研发 | 1 | — | 已完成 (V3) |
| P04 | `hotaru-beam-4x4-ray-turn-puzzle-lab--gem91n6--p04` | 萤光折线 (Hotaru Beam 4×4) 射线折弯次数逻辑谜题实验室 | 常规研发 | 1 | — | 已完成 (V3) |
| P05 | `sabnzbd-ini-usenet-sec-auditor--gem91n6--p05` | SABnzbd `sabnzbd.ini` Usenet 下载器离线安全配置审计器 | 真实需求 | 1 | — | 已完成 (V3) |
| P06 | `bazarr-yaml-subtitle-sec-auditor--gem91n6--p06` | Bazarr `config.yaml` 字幕管理服务离线安全配置审计器 | 真实需求 | 1 | — | 已完成 (V3) |
| P07 | `questdb-conf-tsdb-sec-auditor--gem91n6--p07` | QuestDB `server.conf` 时序数据库离线安全配置审计器 | 真实需求 | 1 | — | 已完成 (V3) |
| P08 | `rfc9457-problem-details-sec-debugger--gem91n6--p08` | RFC 9457 HTTP Problem Details 规范合规与敏感泄露安全调试器 | 真实需求 | 1 | — | 已完成 (V3) |
| P09 | `sundarapandian-2013-chaos-lab--gem91n6--p09` | Sundarapandian-Pehlivan 2013 三维混沌吸引子与最大李雅普诺夫指数实验室 | 常规研发 | 1 | — | 已完成 (V3) |
| P10 | `graylog-conf-siem-sec-auditor--gem91n6--p10` | Graylog `server.conf` SIEM 日志平台离线安全配置审计器 | 真实需求 | 1 | — | 已完成 (V3) |
| P11 | `fibonacci-code-vs-elias-gamma-delta-varint-lab--gem91n6--p11` | 斐波那契编码 vs Elias Gamma / Delta / LEB128 Varint 压缩率与抗比特翻转对比实验 | 探索研发 | 3 | 部分成立 | 已完成 (V3) |
| P12 | `weighted-reservoir-achao-vs-efraimidis-alias-lab--gem91n6--p12` | 加权蓄水池抽样 A-ExpJ vs A-Res / A-Chao / Two-Pass 吞吐与随机数开销对比实验 | 探索研发 | 3 | 有条件成立 | 已完成 (V3) |
| P13 | `fenwick-bit-vs-segtree-prefixsum-naive-rmq-lab--gem91n6--p13` | 树状数组 (Fenwick BIT) vs 迭代线段树 / 前缀和重建 / 朴素数组动态区间和对比实验 | 探索研发 | 3 | 有条件成立 | 已完成 (V3) |
| P14 | `qi-3d-four-wing-chaos-lab--gem91n6--p14` | Qi 2005 三维立方交叉项混沌吸引子与最大李雅普诺夫指数交互实验室 | 常规研发 | 1 | — | 已完成 (V3) |
| P15 | `mtf-rle-vs-raw-rle-bwt-mtf-zlib-entropy-lab--gem91n6--p15` | BWT+MTF+RLE vs MTF+RLE / Raw RLE / LZ77-W255 跨语料无损压缩比对比实验 | 探索研发 | 3 | 有条件成立 | 已完成 (V3) |
| P16 | `slotted-page-heap-storage-engine--gem91n6--p16` | 数据库页内槽位堆存储引擎 (PostgreSQL/InnoDB Slotted Page) 与原子页内紧缩实现 | 常规研发 | 1 | — | 已完成 (V3) |

## 二、4 个探索研发项目实证结论（12 种子配对 t 检验，df=11，t_crit=2.201）

1. **P11 斐波那契编码 vs Elias Gamma / Delta / LEB128 Varint（官方结论：`部分成立`）**
   - `Geometric(p=0.25)`：Elias Gamma (`3.6427 bpi`) 显著优于 Fibonacci (`3.8030 bpi`, `t=+24.00`) 与 LEB128 Varint (`8.0000 bpi`)；
   - `Wide Uniform[1, 1e5]`：LEB128 Varint (`22.7128 bpi`) 最低，Fibonacci (`23.0573 bpi`) 与 Elias Delta (`23.0582 bpi`, `t=-0.235`, 不显著) 持平；
   - **抗单比特翻转鲁棒性**：Fibonacci 凭借 `11` 自同步定界符将单比特翻转扩散破坏限制在 `1.92` 个符号（vs Elias Delta `19.42`、Elias Gamma `8.83`）。
2. **P12 加权蓄水池抽样 A-ExpJ vs A-Res / A-Chao / Two-Pass（官方结论：`有条件成立`）**
   - `N=30000, k=64`：A-ExpJ (`1.285 ms`, `863.2` 次 RNG) 显著快于 A-Res (`6.380 ms`, `30000` 次 RNG) 与 A-Chao (`5.421 ms`)，并与离线 Two-Pass (`1.614 ms`) 耗时无显著差异。
3. **P13 树状数组 (Fenwick BIT) vs 迭代线段树 / 前缀和重建 / 朴素数组（官方结论：`有条件成立`）**
   - `balanced_50pct`：Fenwick BIT (`4.198 ms`) 显著快于迭代线段树 (`5.823 ms`)、前缀和重建 (`147.662 ms`) 与朴素数组 (`19.565 ms`)；
   - `write_heavy_95pct`：O(1) 直接写入的朴素数组 (`2.458 ms`) 反超 Fenwick BIT (`3.111 ms`)。
4. **P15 BWT+MTF+RLE vs MTF+RLE / Raw RLE / LZ77-W255（官方结论：`有条件成立`）**
   - `structured_logs` (`0.3089`) 与 `english_phrases` (`0.2450`) 上 BWT+MTF+RLE 均显著优于纯 Python LZ77-W255 (`0.4218` / `0.3399`)、MTF+RLE 与 Raw RLE；
   - `random_bytes` 高熵不可压数据上因 4 字节主索引头轻微膨胀至 `1.0098`（劣于 Raw RLE `1.0078`）。

## 三、V2 独立评审与 V3 关键修复闭环

- **4 项 `NEEDS_FIX` 全部关闭并复验**：
  - `P04`：修正 HB-1 按钮文案，移除与求解器实测（14/16 格）不符的“16格全覆盖”表述；
  - `P08`：修复正则中误写入的 `\x08` 退格字节为 `\b` 以正确检出 `<script>`，并增加全量 `escHtml()` 转义消除输出区 DOM XSS；
  - `P10`：修复 `http_bind_address` 解析对裸 IPv6 回环 `::1` 的误报，并支持行内 `#` 注释与引号剥离；
  - `P11`：重写 `results.json` 中与实测矛盾的硬编码 `note` 并为 `fib_decode_stream()` 增加 `k < len(FIBS)` 越界保护。
- **其余 11 项次要建议全部落实**：P01/P02 动态画布缩放、P05/P06/P07 注释与 IPv6/路径归一化、P09/P14 Benettin 防除零保护、P12/P13/P15 `paired_t` 负值零方差分支与解码守卫、P16 `update()` 载荷类型检查。
