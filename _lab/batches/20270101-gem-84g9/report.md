# Gemini Random 批次 84 验收报告（`20270101-gem-84g9`）

- **批次编号**：`20270101-gem-84g9`（标签 `gem84g9`，工作分支 `batch/20270101-gem-84g9`）
- **完成时间**：`2027-01-01T10:44:00+09:00`
- **交付规模**：16/16 全新项目（累计 **1,344/1,344** 项目，84 个批次）
- **配额核验**：探索研发 **4/4**（P11、P12、P13、P15），真实需求证据 **5/4**（P05、P06、P07、P08、P10），真实权威参照 **48 条**（每项 3 条），独立评审 **24 人次**（普通项目 1 名 × 12 + 探索项目 3 名 × 4）
- **仓库隔离**：严格限定于 `juglanshutao-sudo/gemini-random`，未向 `codex-random` 写入任何文件

## 16 个全新项目总览

| 槽位 | 项目 ID | 项目名称 | 类别 | 探索研发 | 真实需求 | 评审数 | 官方结论 | 状态 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| P01 | `bighorn-quartic-curve-studio--gem84g9--p01` | 大角羊四次代数曲线 (Bighorn Quartic Curve) 交互工作室 | A | 否 | 否 | 1 | — | 已完成 (V3) |
| P02 | `serpentine-curve-cubic-studio--gem84g9--p02` | 蛇形三次代数曲线 (Serpentine Curve) 交互工作室 | A | 否 | 否 | 1 | — | 已完成 (V3) |
| P03 | `nawabari-4x4-territory-rect-puzzle-lab--gem84g9--p03` | 4×4 领地矩形分割谜题实验室 (Nawabari) | B | 否 | 否 | 1 | — | 已完成 (V3) |
| P04 | `slalom-4x4-diagonal-gate-puzzle-lab--gem84g9--p04` | 4×4 对角斜线无环谜题实验室 (Slalom / Gokigen Naname) | B | 否 | 否 | 1 | — | 已完成 (V3) |
| P05 | `ollama-env-host-sec-auditor--gem84g9--p05` | Ollama `.env` / systemd 服务安全与资源配额审计器 | C | 否 | 是 | 1 | — | 已完成 (V3) |
| P06 | `gotenberg-env-pdf-sec-auditor--gem84g9--p06` | Gotenberg v8 PDF 微服务 SSRF 与鉴权配置安全审计器 | C | 否 | 是 | 1 | — | 已完成 (V3) |
| P07 | `sftpgo-json-env-file-sec-auditor--gem84g9--p07` | SFTPGo `sftpgo.json` 与 `.env` 文件服务器安全审计器 | C | 否 | 是 | 1 | — | 已完成 (V3) |
| P08 | `openssh-authorized-keys-sec-debugger--gem84g9--p08` | OpenSSH `authorized_keys` 离线安全调试与加固器 | C | 否 | 是 | 1 | — | 已完成 (V3) |
| P09 | `molaie-2013-hidden-chaos-lab--gem84g9--p09` | Molaie (2013) 隐藏混沌吸引子三维实验室 | A | 否 | 否 | 1 | — | 已完成 (V3) |
| P10 | `duplicati-env-backup-sec-auditor--gem84g9--p10` | Duplicati `.env` 与 CLI 备份加密及 Web UI 安全审计器 | C | 否 | 是 | 1 | — | 已完成 (V3) |
| P11 | `knuth-shuffle-vs-naive-swap-sortkey-bias-lab--gem84g9--p11` | Knuth 洗牌 vs 朴素全范围交换 vs 随机键排序 vs Sattolo 偏差与性能探索评测 | D | 是 | 否 | 3 | 有条件成立 | 已完成 (V3) |
| P12 | `graham-scan-vs-jarvis-march-monotone-hull-lab--gem84g9--p12` | Andrew 单调链 vs Graham 扫描 vs Jarvis 步进二维凸包探索评测 | D | 是 | 否 | 3 | 有条件成立 | 已完成 (V3) |
| P13 | `cohen-sutherland-vs-liang-barsky-cyrus-clip-lab--gem84g9--p13` | Cohen-Sutherland vs Liang-Barsky vs Cyrus-Beck 二维线段裁剪探索评测 | D | 是 | 否 | 3 | 成立 | 已完成 (V3) |
| P14 | `duffing-ueda-1979-chaos-lab--gem84g9--p14` | Duffing-Ueda (1979) 周期驱动混沌与庞加莱截面实验室 | A | 否 | 否 | 1 | — | 已完成 (V3) |
| P15 | `prim-mst-heap-vs-prim-dense-kruskal-boruvka-lab--gem84g9--p15` | Prim 二叉堆 vs Prim 稠密矩阵 vs Kruskal vs Borůvka 最小生成树密度交叉点探索评测 | D | 是 | 否 | 3 | 部分成立 | 已完成 (V3) |
| P16 | `centroid-decomp-tree-dist-engine--gem84g9--p16` | 树重心分解 (Centroid Decomposition) 动态最近标记点距离引擎 | C | 否 | 否 | 1 | — | 已完成 (V3) |

## 四项探索研发项目 V3 实证结论（12 种子，`df=11, t_crit=2.201`）

1. **P11（洗牌均匀性与速度）— 官方结论：`有条件成立`**
   - Knuth 洗牌严格无偏（`TVD=0.01171`, `χ²=21.90 < 35.17`），显著优于存在组合偏差的 Naive Swap（`TVD=0.06652, t=38.06`）与零不动点 Sattolo（`TVD=0.75000`）。
   - 但在 CPython `n=5,000`（预热 + 10 次重复 + 随机顺序）下，调用 C 层 Timsort 的 Sort-Key（`0.92 ms`）显著快于纯 Python 循环 Knuth（`1.06 ms, t=-35.93`），故速度假设受语言底层实现边界约束。
2. **P12（二维凸包算法对照）— 官方结论：`有条件成立`**
   - 全部 12 种子 × 3 分布 **0 顶点偏差**；Andrew 单调链在均匀正方形（`1.62 vs 1.80 ms, t=35.80`）与高斯点云（`1.63 vs 1.74 ms, t=22.36`）显著快于含 `atan2` 的 Graham 扫描，并在圆周退化点集（`n=500, h=500`）碾压 Jarvis 步进（`0.254 vs 26.90 ms, t=193.14`）。
   - 但在小规模圆周上单调链与 Graham 统计持平（`0.254 vs 0.260 ms, t=1.71`），且 CPython 下 Jarvis 在高斯点云（`3.37 ms`）未超越单调链（`1.63 ms`）。
3. **P13（二维线段裁剪算法对照）— 官方结论：`成立`**
   - 最大端点误差 `4.44e-13`，含零长度/边界共线/过角点退化用例全通过。
   - V3 将区域码函数 `_outcode` 提升至模块级消除闭包分配后，Cohen-Sutherland 在平凡拒绝（`2.95 vs LB 3.10 / CB 3.55 ms, t=6.36 / 15.29`）与平凡接受（`2.63 vs LB 4.38 / CB 5.62 ms, t=6.93 / 47.89`）全面胜出；Liang-Barsky 在重度双边穿越（`4.13 vs CS 6.85 / CB 5.52 ms, t=23.13 / 13.90`）全面胜出。
4. **P15（最小生成树密度交叉点）— 官方结论：`部分成立`**
   - 全部 12 种子 × 3 密度 MST 权值一致（误差 `<1e-6`）；在稠密图（`V=260, p=0.70, E≈23,627`）上，Prim 稠密矩阵版（`2.41 ms`）显著击败全部三项基线（Prim 堆 `6.55 ms t=8.80`、Kruskal `4.96 ms t=16.05`、Borůvka `13.44 ms t=155.99`）。
   - V3 采纳 Reviewer-C 意见消除选择性比较、将 Kruskal 纳入稀疏图全基线判据后，诚实检出在稀疏图（`V=350, E=1050`）上 Kruskal（`0.257 ms`）凭借 C 层 `sorted()` + 扁平并查集显著快于 Prim 二叉堆（`0.365 ms, t=-11.08`），官方结论严格降级为 `部分成立`。

## V2 独立评审与 V3 修复汇总

- **Reviewer-A（数理曲线、逻辑谜题、混沌系统与树算法：P01–P04, P09, P14, P16）**：全部 **PASS**，隐式残差、唯一解穷举（70,878 与 32,625 无环图）、Benettin 李雅普诺夫指数及 3,000 步重心分解模糊测试均一次复核通过。
- **Reviewer-B（安全配置审计工具：P05–P08, P10）**：确认 P08 XSS 防护 PASS，检出 5 项工具的引号行内注释、IPv6 环回 `::1`、复合 Go 时长、`sftpgo.json` 异常数值类型、`from` 逗号通配符、`restrict` 后重开转发及 CLI 非零退出码等问题 → V3 逐项修复并通过全量 Python 自测与 Node.js VM 复验。
- **Reviewer-C（探索基准方法学与诚实性复核：P11, P12, P13, P15）**：检出 P11 种子碰撞、P13 闭包分配偏差与 P15 选择性比较风险 → V3 全面落实预热、多次重复、随机执行顺序、边界断言与非选择性配对检验，四张 `benchmark_plot.png` 均经视觉复检清晰无重叠。
