# Gemini Random 自主研发实验室 · 第 64 批次验收报告（`20261231-gem-64k7`）

- **批次编号**：`20261231-gem-64k7`（标签 `gem64k7`，工作分支 `batch/20261231-gem-64k7`）
- **完成时间**：2026-12-31T16:25:00+09:00
- **本批交付**：16/16 全新项目（探索研发 **4** 个、真实需求证据 **5** 个、独立评审总计 **24** 份，历史 1,008 项目零重叠）
- **累计规模**：Batches 1–64 共 **1,024/1,024** 项目（256 个探索研发、320 个真实需求、1,536 份独立评审）
- **环境说明**：沙箱内无出站公网（`git push` 无法直连 GitHub，已完整打包 Git Bundle 与全量源码归档供本地一键同步）且无 Headless Chromium（前端 HTML/JS 经 Node VM + Python 数值/约束验证器逐项核验）。

## 一、16 个全新项目总览

| 槽位 | 项目 ID | 项目名称 | 类型与评审 | 官方结论 | 状态 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| P01 | `viviani-window-space-curve-studio--gem64k7--p01` | Viviani's Window 维维亚尼球面窗空间曲线 3D 交互工作室 | 交互/求解 (1审) | — | V3 已完成 |
| P02 | `bowtie-quartic-curve-studio--gem64k7--p02` | Bow Curve (Bowtie) 蝴蝶结四次曲线交互工作室 | 交互/求解 (1审) | — | V3 已完成 |
| P03 | `heteromino-4x4-tromino-puzzle-lab--gem64k7--p03` | Heteromino 4×4 三格骨牌拼图与唯一解验证实验室 | 交互/求解 (1审) | — | V3 已完成 |
| P04 | `battleships-4x4-fleet-puzzle-lab--gem64k7--p04` | Battleships 4×4 舰队逻辑谜题与唯一解约束验证实验室 | 交互/求解 (1审) | — | V3 已完成 |
| P05 | `stalwart-toml-mail-sec-auditor--gem64k7--p05` | Stalwart Mail Server config.toml 零依赖安全审计器 | 真实需求 (1审) | — | V3 已完成 |
| P06 | `garage-toml-s3-sec-auditor--gem64k7--p06` | Garage 分布式 S3 对象存储 garage.toml 安全与高可用审计器 | 真实需求 (1审) | — | V3 已完成 |
| P07 | `linkding-env-bookmark-sec-auditor--gem64k7--p07` | Linkding 自托管书签管理器 .env 零依赖安全审计器 | 真实需求 (1审) | — | V3 已完成 |
| P08 | `branca-token-xchacha-sec-debugger--gem64k7--p08` | Branca Token (XChaCha20-Poly1305) 离线结构解析与安全审计调试器 | 真实需求 (1审) | — | V3 已完成 |
| P09 | `linz-sprott-1999-jerk-chaos-lab--gem64k7--p09` | Linz-Sprott (1999) 最简混沌 Jerk 方程 3D 吸引子与 Lyapunov 谱实验室 | 交互/求解 (1审) | — | V3 已完成 |
| P10 | `radicale-cfg-caldav-sec-auditor--gem64k7--p10` | Radicale CalDAV/CardDAV 服务器 INI 配置安全审计器 | 真实需求 (1审) | — | V3 已完成 |
| P11 | `sieve-cache-vs-lru-lfu-fifo-eviction-lab--gem64k7--p11` | SIEVE (NSDI 2024) vs LRU / LFU / FIFO 缓存淘汰策略 12 种子多工况探索实验 | 探索研发 (3审) | 有条件成立 | V3 已完成 |
| P12 | `maglev-consistent-hash-vs-ring-rendezvous-mod-lab--gem64k7--p12` | Google Maglev 一致性哈希 vs 64-Vnode 哈希环 / Rendezvous / Modulo 12 种子探索实验 | 探索研发 (3审) | 有条件成立 | V3 已完成 |
| P13 | `kll-sketch-vs-reservoir-gk-exact-quantile-lab--gem64k7--p13` | KLL Sketch (FOCS 2016) vs Greenwald-Khanna / 同内存 Reservoir 流式分位数 12 种子探索实验 | 探索研发 (3审) | 有条件成立 | V3 已完成 |
| P14 | `tinkerbell-2d-discrete-chaos-map-lab--gem64k7--p14` | Tinkerbell 二维离散混沌映射相图与完整 Lyapunov 谱实验室 | 交互/求解 (1审) | — | V3 已完成 |
| P15 | `fibonacci-search-vs-binary-ternary-interp-lab--gem64k7--p15` | Fibonacci 无除法搜索 vs 二分 / 三分 / 插值搜索 12 种子多分布探索实验 | 探索研发 (3审) | 部分成立 | V3 已完成 |
| P16 | `elias-fano-succinct-monotone-seq-engine--gem64k7--p16` | Elias-Fano 简洁单调序列编码与 next_geq 检索零依赖引擎 | 真实需求 (1审) | — | V3 已完成 |

## 二、4 个探索研发项目核心实证结果（12 种子，配对 t 检验 df=11, t_crit=2.201）

1. **P11 · SIEVE vs LRU / LFU / FIFO 缓存淘汰实验** — 官方结论：**`有条件成立`**
   - 平稳 Zipf：SIEVE `31.30%` vs LRU `36.73%`（`t=-54.89`）、LFU `31.33%`（`t=-2.30`）、FIFO `41.69%`。
   - 20% 扫描污染：SIEVE `46.51%` vs LRU `54.07%`（`t=-68.99`），与 LFU `46.51%` 持平（均快速淘汰单次扫描键）。
   - 热点突变：SIEVE `36.73%` 显著优于 LFU `42.66%`（`t=-9.47`），与 LRU `36.93%` 无显著差异（`t=-0.63`）。
2. **P12 · Google Maglev vs HashRing64 / Rendezvous / Modulo 一致性哈希实验** — 官方结论：**`有条件成立`**
   - 负载 CV：Maglev `3.91%` 显著优于 HashRing64 `12.82%`（`t=-16.58`）。
   - 查表耗时（20,000 键中位值）：Maglev `1.10ms` vs HashRing64 `4.30ms` vs Rendezvous `148.58ms`。
   - 单节点掉线扰动：Maglev `5.04%` 远低于 Modulo `96.93%`，但显著高于 Rendezvous `3.15%`（`t=33.56`）与 HashRing64 `3.24%`（`t=13.68`），经评审由“成立”诚实降级为“有条件成立”。
3. **P13 · KLL Sketch vs GK / 同内存 Reservoir 分位数实验** — 官方结论：**`有条件成立`**
   - V2 评审捕获 GK 查询越界（误差 1.87%–2.30% 违反 ε=1.0%）与 KLL 奇数压缩权重漂移两项阻塞缺陷，V3 修复后 GK 全部 3 工况严格满足 ε<=1.0%（实测 `0.994%`，峰值 `139–203` 项），KLL 满足精确权重守恒（`sum_w==16,000`，峰值 `284` 项）。
   - 最大秩误差：KLL（`0.89% / 0.36% / 0.89%`）在全部 3 类流上显著优于同内存 Reservoir（`3.19% / 3.53% / 4.08%`），与 GK 形成精度与空间开销的条件权衡。
4. **P15 · Fibonacci 无除法搜索 vs Binary / Ternary / Interpolation 实验** — 官方结论：**`部分成立`**
   - V2 评审捕获 clustered 分布 miss 键碰撞导致实际命中率升至 ~67% 的偏差，V3 修正为严格 50%/50% 并加入双向断言后，Fibonacci（`15.60 / 14.74 / 15.42`）在全部 3 分布显著少于 Ternary（`18.54 / 17.33 / 18.31`）且大幅胜过偏斜/聚簇下的 Interpolation（`4383.1 / 511.4`），但相对 Binary（`14.49 / 13.51 / 14.30`）仍有 7.6%–9.1% 比较开销，结论据实自动降级为“部分成立”。

## 三、关键 V2 独立评审阻塞修复与 V3 复验闭环

- **P07 (`audit_linkding.py`, V2 FAIL → V3 PASS)**：从 0 字节空文件完整实现 8 规则零依赖 Linkding `.env` 审计器，自测 8/8 规则全通过（insecure=0/F, hardened=100/A）。
- **P13 (`experiment.py`, V2 FAIL → V3 PASS)**：修复 GK 前驱返回逻辑与 KLL 奇数余项权重守恒，GK 严格达标 ε<=1.0%（0.994%）。
- **P08 (`index.html`, V2 PASS_WITH_FIXES → V3 PASS)**：修复 `innerHTML` DOM XSS、Base62 前导 `0x00` 丢失与 `TTL=0` 解析，Node VM 复验全通过。
- **P05 / P06 / P10（安全审计器集群）**：全面替换为 `ipaddress.is_unspecified` 精确解析（不误报 `10.0.0.0`，覆盖 `[::0]/:port`），补齐熵/哈希长度/缺失文件与解析异常处理。
- **P16 (`elias_fano.py`)**：补计 `select1`/`select0` 采样索引开销（原始位图 `8.56 bits/elem`，含索引总计 `9.85 bits/elem`，压缩 3.25x），修复 `select0` 越界异常。
- **P02 / P11 / P14**：清理草稿注释、扩展参数范围至 `[-1, 1]`、统一 Tinkerbell 等比渲染并展示验证后的 Lyapunov 谱。
