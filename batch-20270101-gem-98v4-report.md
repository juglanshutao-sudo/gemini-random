# Gemini Random 自主研发实验室 — 第 98 批次（`20270101-gem-98v4`）验收报告

- **批次编号**：`20270101-gem-98v4`（标签 `gem98v4`，工作分支 `batch/20270101-gem-98v4`）
- **完成时间**：`2027-01-01T23:55:00+09:00`
- **交付规模**：16/16 全新项目（累计 **1,568/1,568**，与历史 97 批次 1,552 项目零重叠）
- **配额核验**：探索研发项目 **4/4**（P11/P12/P13/P15，均 12 种子配对 t 检验 + 3 名独立评审）、真实需求证据项目 **5/4**（P05/P06/P07/P08/P10）、独立评审总数 **24 人次**、每项目 ≥ 3 个真实权威参照

## 16 项交付总览

| 槽位 | 项目 ID | 项目名称 | 类别 | 探索研发 | 真实需求 | 独立评审 | 官方结论 |
|---|---|---|---|---|---|---|---|
| P01 | `galileo-spiral-polar-kinematics-studio--gem98v4--p01` | Galileo's Spiral 伽利略螺线极坐标运动学交互工作室 | A | 否 | 否 | 1 | — |
| P02 | `doppler-spiral-wavefront-studio--gem98v4--p02` | Doppler Spiral 多普勒螺旋波前与马赫锥交互工作室 | A | 否 | 否 | 1 | — |
| P03 | `canal-view-4x4-sightline-puzzle-lab--gem98v4--p03` | Canal View 4×4 运河视线单连通逻辑谜题实验室 | B | 否 | 否 | 1 | — |
| P04 | `fillapix-4x4-neighborhood-mosaic-puzzle-lab--gem98v4--p04` | Fill-a-Pix (Mosaic) 4×4 九宫格邻域计数逻辑谜题实验室 | B | 否 | 否 | 1 | — |
| P05 | `seaweedfs-toml-objectstore-sec-auditor--gem98v4--p05` | SeaweedFS (security.toml / s3.json) 分布式对象存储离线安全审计器 | C | 否 | 是 | 1 | — |
| P06 | `victoriametrics-flags-tsdb-sec-auditor--gem98v4--p06` | VictoriaMetrics CLI Flags 时序数据库离线安全审计器 | C | 否 | 是 | 1 | — |
| P07 | `chromadb-env-vectordb-sec-auditor--gem98v4--p07` | ChromaDB (.env) 向量数据库离线安全审计器 | C | 否 | 是 | 1 | — |
| P08 | `sshfp-rfc4255-dns-fingerprint-sec-debugger--gem98v4--p08` | SSHFP (RFC 4255 / 6594 / 7479) DNS 主机指纹记录离线安全调试器 | C | 否 | 是 | 1 | — |
| P09 | `may-leonard-3species-cyclic-dynamics-lab--gem98v4--p09` | May-Leonard (1975) 三物种循环竞争异宿环动力学实验室 | A | 否 | 否 | 1 | — |
| P10 | `dragonfly-flags-cache-sec-auditor--gem98v4--p10` | DragonflyDB 内存缓存启动参数离线安全审计器 | C | 否 | 是 | 1 | — |
| P11 | `myers-diff-vs-patience-lcs-naive-diff-lab--gem98v4--p11` | Myers O(ND) vs Patience Diff vs DP-LCS vs Greedy Window 12 种子对照实验 | D | 是 | 否 | 3 | 成立 |
| P12 | `bm25-vs-tfidf-boolean-overlap-ir-lab--gem98v4--p12` | Okapi BM25 vs TF-IDF Cosine vs Raw TF vs Boolean Jaccard 12 种子词法检索对照实验 | D | 是 | 否 | 3 | 已否证 |
| P13 | `platt-vs-temperature-isotonic-uncal-lab--gem98v4--p13` | Temperature Scaling vs Platt Scaling vs Isotonic PAV 12 种子概率校准对照实验 | D | 是 | 否 | 3 | 有条件成立 |
| P14 | `hodgkin-huxley-1952-action-potential-lab--gem98v4--p14` | Hodgkin-Huxley (1952) 枪乌贼巨轴突动作电位门控动力学实验室 | A | 否 | 否 | 1 | — |
| P15 | `kmeans-pp-vs-random-forgy-farthest-init-lab--gem98v4--p15` | k-means++ vs Forgy Random vs Farthest-First vs Uniform Range 12 种子聚类初始化对照实验 | D | 是 | 否 | 3 | 有条件成立 |
| P16 | `lww-element-set-crdt-engine--gem98v4--p16` | LWW-Element-Set (Last-Write-Wins) 无冲突复制数据类型状态引擎 | E | 否 | 否 | 1 | — |

## 4 项探索研发项目 V3 实证结论（12 种子配对 t 检验，df=11，t_crit=2.201）

1. **P11（Myers O(ND) vs Patience vs DP-LCS vs Greedy Window-8）— `成立`**
   - 低编辑率（5%）：Myers 0.034 ms vs DP-LCS 1.490 ms（`t=28.58`），SES 精确一致（11.83）。
   - 高重构（20% 编辑 + 3 移动块）：Patience Hunks 28.58 vs Myers 29.67（`t=4.17`）；Myers SES 92.92 vs Greedy Window-8 194.42（`t=13.23`）。
2. **P12（Okapi BM25 vs TF-IDF Cosine vs Raw TF vs Boolean Jaccard）— `已否证`**
   - 异质长度语料（25–420 词，36 查询/种子）：Okapi BM25 NDCG@10=0.7268 仅优于未归一化 Raw TF（0.4633, `t=60.30`），但显著落后于 TF-IDF Cosine（0.9577, `t=-34.51`）与 Boolean Jaccard（0.9440, `t=-26.98`）。V3 按三名独立评审意见收紧判定为「已否证」，并将 Panel 2 升级为 MAP@10。
3. **P13（Temperature Scaling vs Platt Scaling vs Isotonic PAV）— `有条件成立`**
   - 对称过自信（n_cal=180）：Temperature Scaling ECE=0.0308 / NLL=0.5182 显著优于未校准（`t=28.06`）与 Isotonic PAV（NLL 0.6024, `t=6.86`）。
   - 偏移非对称（n_cal=500）：Platt Scaling（ECE=0.0350, NLL=0.5190）显著击败 Temperature Scaling（ECE=0.0987, `t=13.97`；NLL=0.5448, `t=18.23`）。
4. **P15（k-means++ vs Forgy Random vs Farthest-First vs Uniform Range）— `有条件成立`**
   - k-means++ 显著优于 Forgy（SSE 2712.4 vs 8755.2, `t=6.12`；迭代 4.37 vs 8.88, `t=8.35`）与 Uniform（6064.6, `t=6.38`），并在 12 离群点污染下显著击败 Farthest-First（SSE 16017.3 vs 71678.3, `t=10.34`）；但 V3 新增 H5 检验确认干净无离群点工况下 Farthest-First（SSE 1417.5）显著优于 k-means++（`t=-10.54`），因此官方结论诚实修订为「有条件成立」。

## V3 独立评审修复摘要与环境限制诚实声明

- **安全与解析修复**：P08 新增 `escapeHtml()` 修复 DOM XSS 并加严数字码/主机名大小写与空区域检测；P05/P06/P07/P10 均完成双引号转义状态机、IPv6/端口回环解析、动作动词切分与规则边界加固，自测与回归测试 100% 通过。
- **环境限制诚实记录**：沙箱内无 Headless Chromium（所有前端 HTML/JS 逻辑通过 Node VM 与 Python 验证器复验，4 张 Matplotlib 基准图均经视觉核查）；沙箱无 GitHub PAT/SSH 写凭据，所有提交、合并与账本已在本地 `main` 与 `lab/coordination` 完成并通过 Git Bundle 归档交付。
