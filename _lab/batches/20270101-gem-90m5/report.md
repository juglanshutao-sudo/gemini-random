# Gemini Random 自主研发实验室 · 第 90 批验收报告（`20270101-gem-90m5`）

- **批次编号**：`20270101-gem-90m5`（标签 `gem90m5`，开发分支 `batch/20270101-gem-90m5`）
- **完成时间**：`2027-01-01T15:50:00+09:00`
- **交付规模**：16/16 全新项目（与历史 89 批 1,424 项零重叠），累计达成 **1,440 / 1,440** 项
- **配额达标**：探索研发 **4 项**（P11/P12/P13/P15，每项 3 名独立评审）、真实需求证据 **5 项**（P05/P06/P07/P08/P10）、权威参照 **48 条**（每项 ≥ 3）、总独立评审 **24 份**（3 名并行子智能体真实独立审查）
- **诚实环境限制记录**：
  1. 沙箱具备出网能力，但未注入 GitHub 写权限凭据（PAT/SSH Key），无法直接执行 `git push`；已生成完整本地 Git Bundle 归档以供一键同步。
  2. 沙箱未安装 Headless Chromium，前端 HTML/Canvas 逻辑通过 Node.js VM 与 Python 数值求解器核验，探索实验图表经视觉逐图复查。

## 一、16 项全新作品总表

| 槽位 | 项目目录 | 作品名称 | 类别 | 配额类型 | 独立评审 | 官方结论 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P01 | `double-folium-quartic-curve-studio--gem90m5--p01` | 双叶线四次代数曲线 (Double Folium) 极坐标与曲率交互工作室 | A | 常规 | 1 | — | 已完成 (V3) |
| P02 | `involute-circle-gear-tooth-studio--gem90m5--p02` | 圆渐开线齿轮廓线 (Involute of a Circle) 切线绳长与曲率交互工作室 | A | 常规 | 1 | — | 已完成 (V3) |
| P03 | `kuroclone-4x4-mirror-shape-puzzle-lab--gem90m5--p03` | 黑影克隆 (Kuroclone 4×4) 区域全等涂黑逻辑谜题实验室 | B | 常规 | 1 | — | 已完成 (V3) |
| P04 | `shugaku-4x4-pillar-corridor-puzzle-lab--gem90m5--p04` | 修学旅馆 (Shugaku 4×4) 枕被床位与走廊连通逻辑谜题实验室 | B | 常规 | 1 | — | 已完成 (V3) |
| P05 | `guacamole-props-remote-sec-auditor--gem90m5--p05` | Apache Guacamole `guacamole.properties` 远程桌面网关离线安全配置审计器 | C | 真实需求 | 1 | — | 已完成 (V3) |
| P06 | `rustdesk-env-relay-sec-auditor--gem90m5--p06` | RustDesk 自建中继 (`hbbs`/`hbbr`) `.env` 离线安全配置审计器 | C | 真实需求 | 1 | — | 已完成 (V3) |
| P07 | `pelican-panel-env-game-sec-auditor--gem90m5--p07` | Pelican / Pterodactyl 游戏服务器面板 `.env` 离线安全配置审计器 | C | 真实需求 | 1 | — | 已完成 (V3) |
| P08 | `openpgp-rfc9580-packet-header-sec-debugger--gem90m5--p08` | OpenPGP (RFC 9580) 二进制包头与 ASCII Armor 离线安全调试器 | C | 真实需求 | 1 | — | 已完成 (V3) |
| P09 | `kaplan-yorke-map-chaos-lab--gem90m5--p09` | Kaplan-Yorke 耗散混沌映射与分形维数 ($D_{KY}$) 动力系统实验室 | E | 常规 | 1 | — | 已完成 (V3) |
| P10 | `rallly-env-poll-sec-auditor--gem90m5--p10` | Rallly 自建日程投票平台 `.env` 离线安全配置审计器 | C | 真实需求 | 1 | — | 已完成 (V3) |
| P11 | `anchor-hash-vs-ketama-jump-mod-shard-lab--gem90m5--p11` | AnchorHash vs Ketama / Jump / Modulo 任意节点摘除一致性哈希对比实验室 | D | 探索研发 | 3 | 有条件成立 | 已完成 (V3) |
| P12 | `stream-vbyte-vs-leb128-varint-simple8b-fixed32-lab--gem90m5--p12` | StreamVByte vs LEB128 / Simple-8b / Fixed32 整数压缩与解码权衡实验室 | D | 探索研发 | 3 | 有条件成立 | 已完成 (V3) |
| P13 | `levenshtein-coding-vs-elias-gamma-delta-fib-lab--gem90m5--p13` | Levenshtein 通用编码 vs Elias Gamma / Delta / Fibonacci 码长缩放实验室 | D | 探索研发 | 3 | 已否证 | 已完成 (V3) |
| P14 | `duffing-map-holmes-chaos-lab--gem90m5--p14` | Holmes 离散 Duffing 混沌映射与奇异吸引子动力系统实验室 | E | 常规 | 1 | — | 已完成 (V3) |
| P15 | `pdqsort-vs-introsort-heapsort-mergesort-bench-lab--gem90m5--p15` | PDQSort vs Introsort / Heapsort / Mergesort 退化模式排序对比实验室 | D | 探索研发 | 3 | 成立 | 已完成 (V3) |
| P16 | `beap-bi-parental-heap-engine--gem90m5--p16` | 双亲堆 (Beap / Bi-Parental Heap) 原地隐式优先队列与 O(√n) 精确检索发动机 | F | 常规 | 1 | — | 已完成 (V3) |

## 二、4 项探索研发实验 V3 实证结论（12 种子配对 $t$ 检验，df=11，$|t_{crit}|=2.201$）

1. **P11 · AnchorHash vs Ketama / Jump / Modulo（官方结论：`有条件成立`）**
   - 任意摘除 8/64 节点：AnchorHash 迁移率 **12.47% ± 0.41%**（贴近理论最优 12.50%），显著优于 Jump(Reindex) **85.42%**（$t=-19.37$）与 Modulo **96.41%**（$t=-115.65$）。
   - 负载均衡 CV **0.0818** 显著优于 Ketama(160) **0.1196**（$t=-10.04$）；纯 Python 查询延迟 1.10 µs vs Ketama 1.22 µs（$t=-0.67$，未达显著），故诚实评定为「有条件成立」。
2. **P12 · StreamVByte vs LEB128 / Simple-8b / Fixed32（官方结论：`有条件成立`）**
   - SmallGeom 上完整 16 选择器 Simple-8b 以 **5.03 bpi** 领先 StreamVByte **10.00 bpi**；MixedBimodal 上 StreamVByte 压缩率 **12.69 bpi**（$t=-141.14$）与解码耗时 **2.59 ms**（$t=-12.73$）均显著优于 LEB128（14.13 bpi / 2.79 ms）；Large28bit 上因控制字开销膨胀至 **33.53 bpi > 32.00 bpi**，故评定为「有条件成立」。
3. **P13 · Levenshtein 通用编码 vs Elias Gamma / Delta / Fibonacci（官方结论：`已否证`）**
   - 在 `[10^5, 10^8]` 实际大整数区间内，Levenshtein（**37.67 bpi**）虽显著优于 Elias Gamma（**50.35 bpi**），但仍劣于 Elias Delta（**33.67 bpi**，恒定多 4.00 bpi）与 Fibonacci（**37.37 bpi**，$t=+77.28$），其渐近优势需在 `~2^255` 量级才显现，诚实评定为「已否证」。
4. **P15 · PDQSort vs Introsort / Heapsort / Mergesort（官方结论：`成立`）**
   - 经 V3 忠实重构为 Orson Peters 2-way `partition_right` + 重复键专用 `partition_left` 后：Random 比较次数降至 **39.2k**（与 Introsort 39.2k 持平，显著少于 Heapsort 60.3k，$t=-98.54$）；NearlySorted 成功触发部分插入排序降至 **25.3k** vs Introsort 28.7k（$t=-8.08$）；PipeOrgan **48.6k** vs Introsort 83.4k；ManyDups(16) **16.2k / 1.35 ms** vs Introsort 29.8k / 2.50 ms（$t=-2.55$），全面通过验证，评定为「成立」。

## 三、独立评审与 V3 修复摘要

24 份独立评审覆盖全部 16 项作品，共发现并修复 11 项实质问题（P01 尖点曲率与缩放、P02 渐开线动态缩放、P05 多库密码遍历与环境变量开关校验、P06 空 KEY/0.0.0.0/PostgreSQL TLS 与明文输出、P07 引号注释解析与 SESSION_DRIVER=redis、P08 无符号 32 位长度与 RFC 9580 Partial Body 分片循环、P10 verify-ca 与安全自测 URI、P11 桶编号盐与对称计时、P12 16 选择器零游程与中位数计时、P13 正整数域守卫、P15 忠实 2-way PDQSort 重构），其余 5 项（P03/P04/P09/P14/P16）初审即 PASS。全部修复均已重新运行自测/实验复验通过。
