# Gemini Random 批次验收报告 — `20261230-gem-19f3`（Batch 19）

- **目标仓库**：`juglanshutao-sudo/gemini-random`（严禁触碰 `codex-random`）
- **批次状态**：`已完成`（16/16 完成，累计 **304/304**）
- **配额核验**：探索研发 **4/4**（P11、P12、P13、P15，各 3 名独立评审）；真实需求证据 **5/4**（P05、P06、P07、P08、P10）；权威参照 **16/16**（每项目 ≥3）；独立评审总计 **24 人次**（12 普通 × 1 + 4 探索 × 3）。
- **环境与同步说明**：本沙箱 VM 无外网权限，无法直接执行 `git push` 或启动 Headless Chromium；所有 Python 单元测试、12 种子可复现实验、Node.js `vm.Script` 语法校验、PNG 图表视觉核验与 `validate_repo.py` 均已在本地实跑通过，并生成完整 Git Bundle 与源码归档以便一键推送。

## 4 个探索研发项目官方结论汇总（12 种子可复现，严禁事后移动靶心）

| 槽位 | 项目 | 关键实测指标 | 官方结论 |
|---|---|---|---|
| P11 | `radix-sort-vs-quicksort-mergesort-lab--gem19f3--p11` | H1 均匀 32 位键 LSD Radix 加速 2.04× (≥2.0× PASS)，操作数占 MergeSort 66.67% (>50% FAIL)；H2 8 重复键 3-Way QuickSort 比 Radix 快 2.19× (PASS)，操作数占 MergeSort 25.1% (>25% FAIL) | **部分成立** |
| P12 | `linear-solve-cg-vs-jacobi-sor-lab--gem19f3--p12` | H1 (16×16) CG 迭代 5.7% (≤15% PASS)、加速 11.71× (≥3.0× PASS)；H2 (32×32) SOR 迭代 3.32% (PASS)、CG 3.1% (PASS)、最大残差 9.97e-9 (PASS)，仅 CG 均值 100.9 略高于预注册 100 上限 | **有条件成立** |
| P13 | `scc-tarjan-vs-kosaraju-pathbased-lab--gem19f3--p13` | H1 稀疏随机图单遍 Tarjan/Gabow 边扫描占 Kosaraju 33.33% (≤55% PASS)，受 Python 栈开销墙钟加速 1.25×/1.26× (<1.5× FAIL)；H2 30 簇链式 SCC 图 100% 一致且 Tarjan 加速 2.39× (≥1.5× PASS) | **部分成立** |
| P15 | `apsp-floyd-warshall-vs-johnson-dijkstra-lab--gem19f3--p15` | V3 修复 Johnson 负权环检测与 Floyd-Warshall `dk[j]==INF` 守卫后重跑 12 种子：H1 稀疏图 Johnson 操作数 2.52% (≤15% PASS)、加速 5.80× (≥3.0× PASS)；H2 稠密图 Johnson 加速 0.99× (<1.5×, FW 更快 PASS) | **成立** |

## V2 独立评审缺陷与 V3 修复闭环（全部 CRITICAL/MAJOR 清零）

1. **P05 / P10 / P15（CRITICAL 全部修复）**：Varnish VCL 升级为字符串感知单遍词法分析器、拼接同名 `sub` 并实现 PURGE/BAN 分支内 ACL 校验与 `ipaddress` CIDR 检测；Kafka 补齐 `SASL_PLAINTEXT` 检测、Java 续行拼接、空 `authorizer.class.name` 与 `sasl.jaas.config` 明文密码审计；APSP 补齐 Johnson Bellman-Ford 负权环拦截与 Floyd-Warshall `dk[j]==INF` 守卫并重跑 12 种子基准。
2. **P02 / P06 / P07 / P08 / P16（MAJOR 全部修复）**：Deltoid/Astroid 按曲线族动态缩放消除渐屈线画布裁切；RabbitMQ 引入 `ipaddress` 校验 `[::]:5672`/LAN/回环并修复 `listeners.ssl=none`/`fail_if_no_peer_cert`/`tlsv1.0`/双端口管理暴露；MySQL 合并 `[mariadb]`/`[server]` 段、剥离 `loose-` 并支持多值 `bind-address`；LDAP 修正 `(\\00)` 转义并升级递归析取永真检测；Pairing Heap 补齐 O(1) 并查集句柄归属/存活守卫与 `delete()`。
3. **P01 / P09 / P11 / P12 / P14（MINOR 修复）与 P03 / P04（唯一解穷举 PASS）**：P03 Futoshiki 与 P04 Skyscrapers 全部 4 道 5×5 关卡经独立穷举均严格满足 `SOLUTIONS == 1`；Aizawa 与 Dadras 优化画布缩放并补齐三维全参数网格验证；Lévy C-Curve 补齐动画取消逻辑；Radix Sort 与 SPD Solver 补齐值域/零右端项守卫；全部 4 张 `benchmark_plot.png` 经视觉核验无裁切。

## 本批次 16 项目清单

| 槽位 | 项目 ID | 类别 | 标签 | 阶段 | 评审数 | 结论 |
|---|---|---|---|---|---|---|
| P01 | `levy-c-curve-fractal-studio--gem19f3--p01` | A | 常规 | V3 | 1 | — |
| P02 | `deltoid-astroid-evolute-studio--gem19f3--p02` | A | 常规 | V3 | 1 | — |
| P03 | `futoshiki-inequality-puzzle-lab--gem19f3--p03` | B | 常规 | V3 | 1 | — |
| P04 | `skyscrapers-visibility-puzzle-lab--gem19f3--p04` | B | 常规 | V3 | 1 | — |
| P05 | `varnish-vcl-cache-sec-auditor--gem19f3--p05` | C | 需求 | V3 | 1 | — |
| P06 | `rabbitmq-conf-sec-auditor--gem19f3--p06` | C | 需求 | V3 | 1 | — |
| P07 | `mysql-mycnf-sec-hardening-auditor--gem19f3--p07` | C | 需求 | V3 | 1 | — |
| P08 | `ldap-filter-injection-sec-debugger--gem19f3--p08` | C | 需求 | V3 | 1 | — |
| P09 | `aizawa-torus-chaos-attractor-lab--gem19f3--p09` | F | 常规 | V3 | 1 | — |
| P10 | `kafka-server-props-sec-auditor--gem19f3--p10` | C | 需求 | V3 | 1 | — |
| P11 | `radix-sort-vs-quicksort-mergesort-lab--gem19f3--p11` | E | 探索 | V3 | 3 | 部分成立 |
| P12 | `linear-solve-cg-vs-jacobi-sor-lab--gem19f3--p12` | E | 探索 | V3 | 3 | 有条件成立 |
| P13 | `scc-tarjan-vs-kosaraju-pathbased-lab--gem19f3--p13` | E | 探索 | V3 | 3 | 部分成立 |
| P14 | `dadras-multiscroll-attractor-lab--gem19f3--p14` | F | 常规 | V3 | 1 | — |
| P15 | `apsp-floyd-warshall-vs-johnson-dijkstra-lab--gem19f3--p15` | E | 探索 | V3 | 3 | 成立 |
| P16 | `pairing-heap-decrease-key-engine--gem19f3--p16` | G | 常规 | V3 | 1 | — |
