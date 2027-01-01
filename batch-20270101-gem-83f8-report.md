# Gemini Random 自主研发实验室 — 第 83 批次验收报告 (`20270101-gem-83f8`)

- **批次号**：`20270101-gem-83f8`（标签 `gem83f8`，工作分支 `batch/20270101-gem-83f8`）
- **完成时间**：`2027-01-01T09:58:00+09:00`
- **配额核验**：16/16 全新项目（与历史 82 批 1,312 项 0 重叠）| 探索研发 **4/4** | 真实需求证据 **5/4** | 独立评审 **24 人次**（4 个探索项目各 3 名独立评审，12 个常规项目各 1 名独立评审）
- **累计规模**：Batches 1–83 共 **1,328/1,328** 项（探索研发 332 项、真实需求证据 415 项、累计独立评审 1,992 人次）

## 一、16 个全新项目交付总表

| 槽位 | 项目目录 | 名称 | 分类 | 属性 / 结论 | 独立评审 |
| --- | --- | --- | --- | --- | --- |
| P01 | `ovals-of-cassini-quartic-studio--gem83f8--p01` | 卡西尼卵形线 (Ovals of Cassini) 四次代数曲线交互工作室 | Cat A | 标准 | 1 |
| P02 | `bohemian-dome-quartic-surface-studio--gem83f8--p02` | 波西米亚穹顶 (Bohemian Dome) 四次代数曲面交互工作室 | Cat A | 标准 | 1 |
| P03 | `towers-4x4-visibility-puzzle-lab--gem83f8--p03` | 4×4 摩天楼可见度逻辑谜题实验室 (Towers / Skyscrapers) | Cat B | 标准 | 1 |
| P04 | `unequal-4x4-inequality-puzzle-lab--gem83f8--p04` | 4×4 不等号拉丁方逻辑谜题实验室 (Unequal / Futoshiki) | Cat B | 标准 | 1 |
| P05 | `sonarr-xml-media-sec-auditor--gem83f8--p05` | Sonarr (config.xml) 离线安全配置审计器 | Cat C | 真实需求 | 1 |
| P06 | `radarr-xml-media-sec-auditor--gem83f8--p06` | Radarr (config.xml) 离线安全配置审计器 | Cat C | 真实需求 | 1 |
| P07 | `prowlarr-xml-indexer-sec-auditor--gem83f8--p07` | Prowlarr (config.xml) 索引器离线安全配置审计器 | Cat C | 真实需求 | 1 |
| P08 | `websocket-rfc6455-handshake-sec-debugger--gem83f8--p08` | WebSocket (RFC 6455) 握手校验与 CSWSH 安全调试器 | Cat C | 真实需求 | 1 |
| P09 | `lorenz-96-highdim-chaos-lab--gem83f8--p09` | Lorenz-96 (1996) 五维环耦合大气混沌动力学实验室 | Cat A | 标准 | 1 |
| P10 | `dockge-env-compose-sec-auditor--gem83f8--p10` | Dockge (compose.yaml / .env) 离线安全配置审计器 | Cat C | 真实需求 | 1 |
| P11 | `tarjan-scc-vs-kosaraju-gabow-graph-lab--gem83f8--p11` | Tarjan 单遍 vs Kosaraju 双遍 vs Gabow 路径强连通分量 (SCC) 探索评测 | Cat D | 探索(成立) | 3 |
| P12 | `floyd-cycle-vs-brent-hashset-detect-lab--gem83f8--p12` | Brent 指数步长 vs Floyd 龟兔赛跑 vs HashSet 环检测算法探索评测 | Cat D | 探索(有条件成立) | 3 |
| P13 | `karatsuba-mul-vs-schoolbook-toom3-bigint-lab--gem83f8--p13` | Karatsuba vs 竖式乘法 vs Toom-3 大整数乘法交叉点探索评测 | Cat D | 探索(已否证) | 3 |
| P14 | `ueda-oscillator-forced-chaos-lab--gem83f8--p14` | Ueda (1979) 日式受迫非线性振子混沌实验室 | Cat A | 标准 | 1 |
| P15 | `kd-tree-nn-vs-ball-tree-bruteforce-dim-lab--gem83f8--p15` | KD-Tree vs Ball-Tree vs 暴力扫描高维最近邻维度灾难探索评测 | Cat D | 探索(有条件成立) | 3 |
| P16 | `lfu-cache-o1-eviction-engine--gem83f8--p16` | O(1) 频次桶双向链表 LFU 缓存淘汰引擎 | Cat E | 标准 | 1 |

## 二、4 个探索研发项目核心实验数据与官方结论（12 种子，配对双侧 $t$ 检验 $df=11, t_{crit}=2.201$）

1. **P11 Tarjan vs Kosaraju vs Gabow 强连通分量** — 官方结论：**`成立`**
   - 稀疏 (`deg=2`)：Tarjan `2.127±0.062 ms` vs Kosaraju `2.868±0.52 ms`（`1.349×`, $t=4.873$）；中等 (`deg=5`)：`1.241×`（$t=25.531$）；稠密 (`deg=12`)：`1.349×`（$t=12.186$），三档均显著突破 1.15× 阈值。
2. **P12 Brent vs Floyd vs HashSet 环检测** — 官方结论：**`有条件成立`**
   - $f(x)$ 求值次数削减：短尾长环 `13.94%`（$t=10.412$）、均衡 `17.85%`（$t=4.572$）、长尾短环 `30.08%`（$t=12.46$，越过 ≥20% 阈值）。
   - 墙钟诚实披露：在廉价数组索引 $f(x)$ 上，Brent 因额外分支维护反而比 Floyd 慢 `1.137×`–`1.368×`（$t=-4.552..-5.930$），仅在昂贵状态转移函数下优势才转化为墙钟收益。
3. **P13 Karatsuba vs 竖式 vs Toom-3 大整数乘法交叉点** — 官方结论：**`已否证`**
   - 64 位（L=16, cutoff=8）：竖式 `0.021 ms` 显著快于 Karatsuba `0.029 ms`（$t=-12.478$）；512 位（L=128）附近交叉（`1.248 ms` vs `1.246 ms`, `1.002×`）；1024 位（L=256）Karatsuba 显著快于竖式（`3.846 ms` vs `5.25 ms`, `1.365×`, $t=20.96$），但未达到预注册 `≥1.5×` 判据，按严格证伪规则判定「已否证」。
4. **P15 KD-Tree vs Ball-Tree vs 暴力扫描高维最近邻** — 官方结论：**`有条件成立`**
   - V3 移除叶循环冗余 `math.sqrt` 后，低维 $d=2$ 下 Ball-Tree (`0.556 ms`, `14.699×`) 与 KD-Tree (`0.702 ms`, `11.646×`) 均大幅领先暴力扫描 (`8.173 ms`)；但在 $d=12$ 时剪枝崩塌（访问率 `93.8%` / `92.6%`），$d=20$ 退化为 100.0% 全量访问并显著慢于暴力扫描（`0.817×` / `0.646×`）。

## 三、V2 独立评审与 V3 关键修复闭环

- **安全审计与前端加固**：修复 `P08` DOM XSS（`escapeHtml`）、`Connection` 精确分词、`Origin` 回环主机校验及重复请求头走私告警；加固 `P05`/`P06`/`P07` XXE/DTD 拒绝、`<Config>` 根节点校验、ApiKey 十六进制与熵校验及非回环 `DisabledForLocalAddresses` 检测；加固 `P10` `:ro` docker.sock、显式 `0.0.0.0` 端口及带引号敏感变量检测。
- **几何与动力学精度修复**：修复 `P01` 双分离卵内支探针与原点奇点曲率标识、`P02` 大半径自适应投影缩放、`P09` `F=12.0` 预设与动态包围盒缩放、`P14` 与验证器对齐初始条件 `(2.5, 0.0)`。
- **探索实验方法学升级**：四个实验全部引入预热、随机顺序、中位数计时（P11–P13）与误差棒图表；4 张 `benchmark_plot.png` 经视觉复检清晰无重叠。

## 四、环境限制诚实记录

- 沙盒内无 Headless Chromium，前端 HTML/JS 核心算法与安全规则均通过 Node.js VM 沙盒与配套 Python 验证器完成自动化复验。
- 沙盒内未配置 GitHub PAT / SSH 密钥，因此无法直接执行 `git push` 至远端私有仓库；已打包完整 Git Bundle（`gemini-random-git-bundle-b1-b83.zip`）与全量源码归档供一键无强制推送同步。
