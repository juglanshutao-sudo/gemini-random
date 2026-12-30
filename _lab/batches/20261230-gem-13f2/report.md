# Gemini Random Batch 13 验收报告 (`20261230-gem-13f2`)

- **批次编号**：`20261230-gem-13f2`（标签 `gem13f2`，工作分支 `batch/20261230-gem-13f2`）
- **交付规模**：16/16 全新零重叠项目（累计全库 **208/208** 个项目，13 批次）
- **硬配额达标**：探索研发 **4/4**（P11, P12, P13, P15）、真实需求证据 **5/4**（P05, P06, P07, P08, P10）、独立评审 **24** 份（3 名独立只读子智能体评审，探索项目均 3 份，普通项目均 1 份）、每项目 ≥ 3 个真实权威参照

## 1. 探索研发项目官方结论汇总（12 种子 V3 复验）

| 槽位 | 项目 | V3 关键实验结果 | 官方结论 |
| :--- | :--- | :--- | :--- |
| P11 | `nelder-mead-vs-bfgs-optim-lab--gem13f2--p11` | 6D Rosenbrock 上 BFGS 成功率 **66.7%**（4 次陷入非全局局部极小 `f≈3.97`，加梯度停机后均耗降至 795 次，较 NM 仅减 25.2%，H1 未达标）；含噪二次型上 NM 误差较 FD-BFGS 降低 **97.09%**（H2 达标） | **部分成立** |
| P12 | `bloom-countmin-heavy-hitter-lab--gem13f2--p12` | 2048 计数器下 CM-CU 较 CM 降低 s=1.1 误差 **99.96%**，Space-Saving 召回 **100.0%**；V3 新增真流式 CM-CU+Top-50 堆（召回 **99.67%**）与等字节预算 Space-Saving（512 槽，召回 **99.83%**、误差 0.00017） | **有条件成立** |
| P13 | `bidirectional-astar-grid-lab--gem13f2--p13` | 随机障碍网格上 A* 较 Dijkstra 减少扩展 **59.0%**（0% 次优），但双向 A* 仅再减 **12.71%**（<25%，H1 未达标）且在四房间地图反增 +55.9%；加权 A*（w=1.5，V3 启用重开节点）在四房间减扩 **60.26%**、均值次优 **2.1018%**（最大 3.7911%，H2 达标） | **部分成立** |
| P15 | `simhash-vs-minhash-dedup-lab--gem13f2--p15` | V3 修复 MinHash `uint64` 溢出并改用 2-通用梅森素数 `P=2^31-1` 验证无偏；预注册固定阈值 0.40 下 20% 词元变异导致 3-shingle 真 Jaccard 均值降至 **0.3403**，MinHash F1=**0.208**（H1 失败；最优阈值诊断 F1=**1.0**）；35% 模板注入下 MinHash AUC=**1.0** 但仅领先 SimHash **+0.0421**（<+0.08，H2 失败） | **已否证** |

## 2. 本批次 16 个项目清册

| 槽位 | 项目 ID | 类别 | 属性 | 独立评审 | 状态 |
| :--- | :--- | :--- | :--- | :---: | :--- |
| P01 | `truchet-smith-tile-mosaic--gem13f2--p01` | A | 普通项目 | 1 | V3 已完成 |
| P02 | `clifford-dejong-strange-attractor--gem13f2--p02` | A | 普通项目 | 1 | V3 已完成 |
| P03 | `mancala-kalah-minimax-arena--gem13f2--p03` | B | 普通项目 | 1 | V3 已完成 |
| P04 | `hitori-constraint-puzzle-lab--gem13f2--p04` | B | 普通项目 | 1 | V3 已完成 |
| P05 | `http-hsts-security-headers-lint--gem13f2--p05` | C | 真实需求证据 | 1 | V3 已完成 |
| P06 | `terraform-state-secret-audit--gem13f2--p06` | C | 真实需求证据 | 1 | V3 已完成 |
| P07 | `openapi-pagination-rate-lint--gem13f2--p07` | C | 真实需求证据 | 1 | V3 已完成 |
| P08 | `cron-systemd-calendar-converter--gem13f2--p08` | C | 真实需求证据 | 1 | V3 已完成 |
| P09 | `rose-curve-maurer-geom-studio--gem13f2--p09` | F | 普通项目 | 1 | V3 已完成 |
| P10 | `codeowners-coverage-lint--gem13f2--p10` | D | 真实需求证据 | 1 | V3 已完成 |
| P11 | `nelder-mead-vs-bfgs-optim-lab--gem13f2--p11` | E | 探索研发(`部分成立`) | 3 | V3 已完成 |
| P12 | `bloom-countmin-heavy-hitter-lab--gem13f2--p12` | E | 探索研发(`有条件成立`) | 3 | V3 已完成 |
| P13 | `bidirectional-astar-grid-lab--gem13f2--p13` | E | 探索研发(`部分成立`) | 3 | V3 已完成 |
| P14 | `doppler-mach-cone-acoustics--gem13f2--p14` | F | 普通项目 | 1 | V3 已完成 |
| P15 | `simhash-vs-minhash-dedup-lab--gem13f2--p15` | E | 探索研发(`已否证`) | 3 | V3 已完成 |
| P16 | `van-emde-boas-priority-engine--gem13f2--p16` | G | 普通项目 | 1 | V3 已完成 |

## 3. V2 独立评审与 V3 关键修复摘要

- **前端与物理可视化（P01–P04, P08, P14）**：修复 P01 Carlson 两级子瓦片棋盘奇偶连续性与经典 Truchet 4 朝向；修复 P02 Lyapunov 指数按实际步数归一化与对角扰动；修复 P03 `aiTimer` 竞态取消与终局估值尺度统一；修复 P04 重复对双计与 BFS O(1) 队头指针；升级 P08 支持 POSIX OR vs systemd AND 方向感知仿真、`01/N` 日期步进与 `daily/hourly/weekly/monthly` 简写；对齐 P14 亚音速阈值 `M<0.99`、`srcX=90` 与波前发射周期频率耦合。
- **工程审计 CLI 与数据结构（P05–P07, P10, P16）**：强化 P05 全量 HSTS 检查（显式标记 `max-age=0`）、CSP `frame-ancestors` 真实值校验、`Referrer-Policy` 末有效词元语义及 CORP/COEP（HDR-008）；升级 P06 递归扫描嵌套输出、扩展 5 类新密钥正则并新增 `TFS-005`；升级 P07 本地 `#/components` `$ref` 解析与单例 GET 豁免；升级 P10 编译 gitignore 风格 `*` vs `**` 正则并检出目录包含遮蔽；加固 P16 `bool` 键拦截并扩充 4 档全集（U=2, 8, 32, 65536）1,950 步随机模糊测试。
- **探索研发实验（P11, P12, P13, P15）**：P11 补齐 BFGS 梯度停机并记录局部极小陷阱计数；P12 新增真流式 `CM-CU+Top-50 堆` 与等字节预算 `Space-Saving` 诊断组；P13 为加权 A* 启用节点重开并补充最大次优率与逐种子胜率；P15 修复严重 `uint64` 溢出为 `P=2^31-1` 无偏 2-通用哈希，并在不移动预注册标尺的前提下补充最优阈值诊断与图例避让。

## 4. 环境与交付说明

- **验证结果**：10/10 Python 自检与数值校验通过、7/7 HTML Node.js `vm.Script` 语法及核心逻辑校验通过、4/4 探索实验 V3 12 种子图表均已完成视觉人工复核、全库 `validate_repo.py` 0 错误通过。
- **环境限制诚实记录**：沙盒容器未开通外网出站权限（`git push` 受限）且浏览器端 GitHub 网页上传受安全策略限制，因此本批次已完整合并至本地 `main` 并更新 `lab/coordination`，同时打包全量源码、Git Bundle 与静态目录交付本地一键推送同步。
