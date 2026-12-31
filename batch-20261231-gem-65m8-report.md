# Gemini Random 自主研发实验室 — 批次 `20261231-gem-65m8` 验收报告

- **批次号**：`20261231-gem-65m8`（第 65 批，唯一标签 `gem65m8`）
- **开发分支**：`batch/20261231-gem-65m8`（合并至 `main`）
- **完成时间**：`2026-12-31T17:15:00+09:00`
- **配额达成**：16/16 全新项目（与历史 1,024 项零重叠）｜探索研发 **4 项**（配额 ≥ 4）｜真实需求证据 **5 项**（配额 ≥ 4）｜独立评审 **24 份**（探索项目各 3 份、普通项目各 1 份）
- **累计规模**：仓库总量推进至 **1,040 / 1,040 项**（65 批：探索研发 260 项、真实需求 325 项、独立评审 1,560 份）

## 项目交付总览

| 槽位 | 项目 ID | 项目名称 | 类别 | 属性与官方结论 | 独立评审数 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| P01 | `kulp-quartic-curve-studio--gem65m8--p01` | Kulp Quartic 尖顶四次曲线交互与微分几何分析工作室 | A | 常规项目 | 1 | 已完成 (V3) |
| P02 | `trisectrix-ceva-cycloid-studio--gem65m8--p02` | Ceva's Trisectrix 塞瓦三等分角线极坐标交互与角三等分演示工作室 | A | 常规项目 | 1 | 已完成 (V3) |
| P03 | `square-jam-4x4-rectangle-puzzle-lab--gem65m8--p03` | Square Jam 4×4 矩形划分逻辑谜题与唯一解约束验证实验室 | B | 常规项目 | 1 | 已完成 (V3) |
| P04 | `paint-area-4x4-region-puzzle-lab--gem65m8--p04` | Paint Area 4×4 区域涂色逻辑谜题与唯一解约束验证实验室 | B | 常规项目 | 1 | 已完成 (V3) |
| P05 | `ghostfolio-env-wealth-sec-auditor--gem65m8--p05` | Ghostfolio .env 自托管资产管理平台零依赖安全审计器 | C | 真实需求 | 1 | 已完成 (V3) |
| P06 | `writefreely-ini-blog-sec-auditor--gem65m8--p06` | WriteFreely config.ini 联邦博客平台零依赖安全审计器 | C | 真实需求 | 1 | 已完成 (V3) |
| P07 | `shiori-env-bookmark-sec-auditor--gem65m8--p07` | Shiori .env 自托管书签管理器零依赖安全审计器 | C | 真实需求 | 1 | 已完成 (V3) |
| P08 | `svcb-https-rfc9460-dns-sec-debugger--gem65m8--p08` | RFC 9460 SVCB/HTTPS DNS 记录解析与安全合规调试器 | C | 真实需求 | 1 | 已完成 (V3) |
| P09 | `oregonator-bz-oscillator-chaos-lab--gem65m8--p09` | Oregonator Belousov-Zhabotinsky 化学振荡器刚性 ODE 交互实验室 | A | 常规项目 | 1 | 已完成 (V3) |
| P10 | `zipline-env-filehost-sec-auditor--gem65m8--p10` | Zipline .env 自托管文件与短链服务器零依赖安全审计器 | C | 真实需求 | 1 | 已完成 (V3) |
| P11 | `simple9-vs-varint-elias-delta-fixed32-lab--gem65m8--p11` | Simple-9 vs LEB128 Varint / Elias-Delta / Fixed-32 整数压缩 12 种子多工况探索实验 | D | 探索研发（有条件成立） | 3 | 已完成 (V3) |
| P12 | `cordic-vs-taylor-pade-lut-trig-lab--gem65m8--p12` | CORDIC-16 vs Taylor-7 / Padé-[3/2] / Linear-LUT-256 三角函数逼近 12 种子多区间探索实验 | D | 探索研发（已否证） | 3 | 已完成 (V3) |
| P13 | `mo-algorithm-vs-prefix-sqrt-naive-distinct-lab--gem65m8--p13` | Mo's Algorithm (Serpentine & Hilbert) vs Unsorted-Slide / Naive-Scan 区间不同元素查询 12 种子探索实验 | D | 探索研发（有条件成立） | 3 | 已完成 (V3) |
| P14 | `rulkov-2001-chaotic-neuron-map-lab--gem65m8--p14` | Rulkov (2001) 混沌脉冲神经元二维离散映射交互与李雅普诺夫指数实验室 | A | 常规项目 | 1 | 已完成 (V3) |
| P15 | `pollard-rho-vs-trial-fermat-brent-factor-lab--gem65m8--p15` | Pollard-Rho (Floyd & Brent) vs Fermat 平方差 / Trial Division 整数分解 12 种子多工况探索实验 | D | 探索研发（已否证） | 3 | 已完成 (V3) |
| P16 | `min-max-heap-double-ended-pq-engine--gem65m8--p16` | Min-Max Heap (Atkinson 1986) 零依赖双端优先队列引擎 | E | 常规项目 | 1 | 已完成 (V3) |

## 四项探索研发官方结论摘要（12 种子配对 t 检验，df=11, t_crit=2.201）

1. **P11（Simple-9 vs LEB128 Varint / Elias-Delta / Fixed-32）— `有条件成立`**：36/36 无损往返校验通过；Small Geometric 下 Simple-9（3.69 bpi）显著优于 Varint（8.00 bpi, t=-455.324），但在 Bursty Zipf 下略逊于 Varint（9.70 vs 9.33 bpi），大范围均匀分布 [2^20, 2^28) 退化为 32.00 bpi 与 Fixed-32 持平。
2. **P12（CORDIC-16 vs Taylor-7 / Padé-[3/2] / Linear-LUT-256）— `已否证`**：全局占优假设被否证。高角度 [3π/8, π/2] 下 CORDIC-16（MAE 2.95e-6）优于 LUT-256（3.06e-6）与多项式基线；低角度 [0, π/8] 下 Taylor-7（6.13e-11）、Padé-[3/2]（3.90e-8）与 LUT-256（6.09e-7）误差低 1–5 个数量级；全象限由 LUT-256（2.00e-6）显著胜出。
3. **P13（Mo's Algorithm vs Unsorted-Slide / Naive-Scan）— `有条件成立`**：36/36 精确一致性校验通过；随机长区间（降幅 89.2%）与对抗交替区间（降幅 98.5%）大幅领先，但在短局部窗口（len≤40）下较 Naive-Scan（17.7k vs 21.1k）仅降 15.9%，未达全场景 >50% 降幅门槛。
4. **P15（Pollard-Rho Floyd/Brent vs Fermat / Trial Division）— `已否证`**：3,456 次分解乘积 100% 验真；单一算法全局最优假设被否证。均衡 30 位半素数下 Brent（292.51 步）显著优于 Floyd（380.41 步）与 Trial（14,349.72 步）；近因子（|p−q|≤400）下 Fermat 仅需 1.0 步即命中；小因子下 Pollard-Rho 与试除法均在百步内完成。

## 独立评审与 V3 修复闭环（24 份独立评审）

- **P06（WriteFreely 审计器）**：修复 `[::1]` 方括号与 `127.0.0.1:5432` 端口后缀导致的回环误报，升级 INI 成对去引号；边界用例 `findings=[]` 复验通过。
- **P07（Shiori 审计器）**：将 `/tmp` 临时目录检查收紧为精确集合或子路径前缀，消除 `/tmpfs-persistent/shiori` 误报；边界用例 `findings=[]` 复验通过。
- **P08（RFC 9460 SVCB/HTTPS 调试器）**：按 RFC 4291 重写 `isValidIPv6`（严格拦截 `:::`、孤立首尾冒号并支持 IPv4 映射 `::ffff:192.0.2.1`），Node VM 11/11 正反例全通过。
- **P10（Zipline 审计器）**：扩展布尔解析兼容 `on` / `off` 写法，复验 `--self-test` 全通过。
- **P11（Simple-9 实验）**：为三套编码器新增负整数 `ValueError` 防御校验并修正范围注释为 `[0, 2^24)`。
- **P12（CORDIC 实验）**：`sin_lut256` 补齐下界夹紧、`beats_high_poly` 补齐 `significant_005` 校验并精修结论量级措辞。
- **P13（Mo 算法实验）**：缩短图表标题并调整字号至 `10.2`，视觉复检 `benchmark_plot.png` 确认零裁切、零重叠，并补齐 `significant_005` 校验。
- **P14（Rulkov 神经元）**：增加 `norm > 0` 防护并将画布 y 轴视野扩展至 `[-4.0, 2.0]`。
- **P15（Pollard-Rho 实验）**：为 `factor_fermat` 新增 `n<=3`、`n%2==0`、`a*a==n` 与 `a<=(n+1)//2` 终止保护，复验 `factor_fermat(10)=(2,1)` 与素数安全终止。

## 环境限制诚实记录

- **外网推送限制**：当前沙盒 VM 无出站网络权限，无法直接执行 `git push` 推送至 `juglanshutao-sudo/gemini-random`；已保留完整本地仓库提交与离线 Git Bundle 归档供一键同步。
- **浏览器引擎限制**：沙盒环境未安装 Headless Chromium；所有前端交互与 RFC 校验均通过 Node.js VM 沙盒执行测试及 Python 数值/约束验证器完成实测，所有 Matplotlib 图表均经视觉检查复核。
