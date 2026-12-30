# Gemini Random 批次验收报告 — `20261230-gem-17d2`（Batch 17）

- **目标仓库**：`juglanshutao-sudo/gemini-random`（严禁触碰 `codex-random`）
- **批次状态**：`已完成`（16/16 完成，累计 **272/272**）
- **配额核验**：探索研发 **4/4**（P11、P12、P13、P15，各 3 名独立评审）；真实需求证据 **5/4**（P05、P06、P07、P08、P10）；权威参照 **16/16**（每项目 ≥3）；独立评审总计 **24 人次**（12 普通 × 1 + 4 探索 × 3）。
- **环境与同步说明**：本沙箱 VM 无外网权限，无法直接执行 `git push` 或启动 Headless Chromium；所有 Python 单测、12 种子复现实验、Node.js `vm.Script` 语法校验、PNG 图表视觉核验与 `validate_repo.py` 均已本地实跑通过，并提供完整 Git Bundle 与全量源码归档以便一键推送。

## 4 个探索研发项目官方结论汇总（12 种子可复现，严禁事后移动靶心）

| 槽位 | 项目 | 关键实测指标 | 官方结论 |
|---|---|---|---|
| P11 | `convex-hull-graham-vs-andrew-jarvis-lab--gem17d2--p11` | H1 Jarvis/Andrew=8.72× (PASS), Quickhull/Andrew=132.32% (FAIL); H2 Circle Jarvis/Andrew=133.84× (FAIL), Andrew=2.981N (PASS) | **部分成立** |
| P12 | `svd-truncated-vs-randomized-rsvd-lab--gem17d2--p12` | H1 快衰减超额误差 0.0% (PASS), 加速 8.05× (PASS); H2 慢衰减 q=0 16.03%→q=2 0.22% (降幅 98.62%, PASS) | **成立** |
| P13 | `bwt-mtf-vs-lz77-rle-compress-lab--gem17d2--p13` | H1 日志 BWT 0.928 bpb / Zlib 0.785 bpb, 较 Raw RLE 降 93.95% (PASS); H2 随机噪声最低 8.022 bpb ≥8.0 (PASS)；V3 补全 BWT+MTF+RLE 无损往返解码 | **成立** |
| P15 | `kruskal-vs-prim-boruvka-mst-lab--gem17d2--p15` | H1 稀疏 Prim_Heap 1.12% / Kruskal 0.84% / Borůvka 4.0 轮 (PASS); H2 稠密 Kruskal/Prim_Dense 墙钟 0.41× (FAIL，C Timsort 快于纯 Python 标量循环) | **部分成立** |

## V2 独立评审高危缺陷与 V3 修复闭环

1. **P03（CRITICAL） & P04（CRITICAL）**：评审 #1 穷举发现 V1 内置数桥与数墙关卡存在多解或无解；V3 通过独立 Python 穷举验证替换为 4 道精确 `SOLUTIONS == 1` 的 5×5 唯一解关卡。
2. **P06（CRITICAL）**：评审 #2 发现硬编码密钥 `$` 绕过、带端口镜像漏报与全局 DinD 误报；V3 全面切换至 PyYAML AST 作用域解析并通过全量回归自测。
3. **P05 / P07 / P08 / P10 / P14（MAJOR）**：分别补齐 Apache 块级栈与严格 Header 正则、Traefik YAML/TOML 双 AST 解析、WireGuard 合法 Curve25519 示例密钥与 128 位 IPv6 BigInt 冲突检测、OpenSSH first-match-wins 与 Match 块隔离、Chua 电路 `dt=0.005` 与发散中断守卫。
4. **P13 / P15（MAJOR）**：P13 补齐 LF-mapping 逆 BWT/MTF/RLE 无损往返解码并移除死代码；P15 改为真实排序比较与 DSU 步数统计，同时诚实保留 H2 否证结论。
