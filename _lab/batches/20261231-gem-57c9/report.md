# Gemini Random 自主研发批次验收报告 — Batch 57 (`20261231-gem-57c9`)

- **批次号**：`20261231-gem-57c9`（标签 `gem57c9`，工作分支 `batch/20261231-gem-57c9`）
- **完成时间**：`2026-12-31T12:10:00+09:00`
- **配额核验**：16/16 全新项目（与历史 896 项零重叠）｜探索研发 **4 项**（`P11` 部分成立、`P12` 成立、`P13` 成立、`P15` 成立）｜真实需求证据 **5 项**（`P05`、`P06`、`P07`、`P08`、`P10`）｜独立评审 **24 人次**（探索项目各 3 名、普通项目各 1 名，由 3 名独立只读评审子智能体完成）
- **仓库累计进度**：**57 批次 · 912/912 项目**（探索 228 项、真实需求 285 项、独立评审 1,368 人次）

## 项目清单与验收状态

| 槽位 | 项目 ID | 名称 | 分类 | 属性 / 结论 | 独立评审 | 状态 |
|---|---|---|---|---|---:|---|
| P01 | `torpedo-quartic-curve-studio--gem57c9--p01` | Torpedo 鱼雷四次曲线极坐标与隐式解析工作室 | A | 普通研发 | 1 | V3 已完成 |
| P02 | `cartesian-oval-optics-quartic-studio--gem57c9--p02` | Cartesian Oval 笛卡尔卵形光学折射四次曲线工作室 | A | 普通研发 | 1 | V3 已完成 |
| P03 | `ayeheya-4x4-symmetric-room-puzzle-lab--gem57c9--p03` | Ayeheya 4×4 房间对称涂黑逻辑谜题与唯一解验证实验室 | B | 普通研发 | 1 | V3 已完成 |
| P04 | `mochinyoro-4x4-white-rect-puzzle-lab--gem57c9--p04` | Mochinyoro 4×4 白色矩形块逻辑谜题与唯一解验证实验室 | B | 普通研发 | 1 | V3 已完成 |
| P05 | `audiobookshelf-env-media-sec-auditor--gem57c9--p05` | Audiobookshelf 自托管有声书服务 .env 安全审计器 | C | 真实需求 | 1 | V3 已完成 |
| P06 | `calibre-web-env-ebook-sec-auditor--gem57c9--p06` | Calibre-Web 自托管电子书服务 .env 安全审计器 | C | 真实需求 | 1 | V3 已完成 |
| P07 | `tandoor-recipes-env-sec-auditor--gem57c9--p07` | Tandoor Recipes 自托管食谱平台 .env 安全审计器 | C | 真实需求 | 1 | V3 已完成 |
| P08 | `cwt-rfc8392-claims-sec-debugger--gem57c9--p08` | RFC 8392 CBOR Web Token (CWT) 与 COSE 声明离线安全调试器 | C | 真实需求 | 1 | V3 已完成 |
| P09 | `sprott-case-c-minimal-chaos-lab--gem57c9--p09` | Sprott Case C 极简三维混沌吸引子与 Lyapunov 指数实验室 | A | 普通研发 | 1 | V3 已完成 |
| P10 | `karakeep-hoarder-env-sec-auditor--gem57c9--p10` | Karakeep (Hoarder) 自托管书签归档服务 .env 安全审计器 | C | 真实需求 | 1 | V3 已完成 |
| P11 | `fibonacci-zeckendorf-vs-elias-varint-lab--gem57c9--p11` | Fibonacci (Zeckendorf) vs Elias-Gamma、Elias-Delta 与 LEB128 Varint 整数通用编码探索实验 | D | 探索(部分成立) | 3 | V3 已完成 |
| P12 | `move-to-front-vs-transpose-count-list-lab--gem57c9--p12` | 自组织线性表：Move-to-Front vs Transpose、Freq-Count 与 Static-Opt 探索实验 | D | 探索(成立) | 3 | V3 已完成 |
| P13 | `combsort-vs-cocktail-bubble-insertion-lab--gem57c9--p13` | Comb Sort (gap=1.3) vs Cocktail Shaker、Bubble 与 Insertion Sort 探索实验 | D | 探索(成立) | 3 | V3 已完成 |
| P14 | `sprott-case-d-minimal-chaos-lab--gem57c9--p14` | Sprott Case D 极简三维混沌吸引子与 Lyapunov 指数实验室 | A | 普通研发 | 1 | V3 已完成 |
| P15 | `twoway-crochemore-vs-bm-galil-kmp-lab--gem57c9--p15` | Crochemore-Perrin Two-Way vs BMH、KMP 与 Naive 精确字符串匹配探索实验 | D | 探索(成立) | 3 | V3 已完成 |
| P16 | `two-three-balanced-tree-engine--gem57c9--p16` | 纯 Python 零依赖 2-3 平衡多路搜索树引擎（含全不变量校验与模糊测试） | E | 普通研发 | 1 | V3 已完成 |

## 探索研发项目实测摘要（12 种子配对 t 检验，`df=11, t_crit=2.201`）

1. **P11 Fibonacci (Zeckendorf) vs Elias-Gamma / Elias-Delta / LEB128-Varint** — 官方结论：**`部分成立`**
   - `Zipf-1.5`（截断连续 Pareto 近似）：Fibonacci `5.3324` bpi < Elias-Delta `5.6819` < Elias-Gamma `5.7669` < LEB128-Varint `8.7068`（H1 成立）。
   - `Geometric-p0.05`：Fibonacci `6.5185` bpi < Elias-Gamma `7.4236` < Elias-Delta `7.5101` < LEB128-Varint `8.0103`（H2 成立）。
   - `LogUniform-1e6`（H3 证伪）：Fibonacci `15.5837` bpi 显著优于 Elias-Delta `15.9433` bpi（`t=-134.998`），与 LEB128-Varint `15.5726` bpi 统计持平（`t=1.116`）。
2. **P12 Move-to-Front vs Transpose / Freq-Count / Static-Opt** — 官方结论：**`成立`**
   - `Locality-Burst`：MTF `17.432` ≪ Static-Opt `52.719` < Freq-Count `57.130` < Transpose `106.102`。
   - `Zipf-1.2`：Static-Opt `25.337` < Freq-Count `29.387` < MTF `38.279` < Transpose `59.963`。
   - `Uniform`：在线算法均收敛至 `~128.6`（理论值 `128.5`）；有限样本事后最优 Static-Opt 为 `115.765`。
3. **P13 Comb Sort vs Cocktail / Bubble / Insertion Sort** — 官方结论：**`成立`**
   - `Random`：CombSort `11,790.1` 较 Bubble `178,020.7` 减少 93.4%。
   - `Turtle-Heavy`：CombSort `11,290.9` 较 Cocktail `92,129.0`（确定性 `std=0`）减少 87.7%。
   - `Nearly-Sorted`：Insertion `610.8` ≪ Cocktail `1,231.9` ≈ Bubble `1,234.3` ≪ CombSort `10,642.0`（确定性 `std=0`）。
4. **P15 Crochemore-Perrin Two-Way vs BMH / KMP / Naive** — 官方结论：**`成立`**
   - `ASCII-26`：BMH `2,886.8` ≪ Two-Way `29,222.5` < KMP `31,134.7` < Naive `31,471.9`。
   - `Periodic-Binary`（`baaaaaaaaaaaaaaa`）：Two-Way `29,992.1` ≈ KMP `30,000.0` ≪ BMH `447,777.8`，且 Two-Way 全工况严格满足 `≤ 2n = 60,000`。
   - 命名透明说明：目录名保留协调登记时的 `bm-galil`，实际实现基线为标准 BMH（未启用 Galil 规则）。

## V2 → V3 独立评审整改摘要

- **高危缺陷闭环（P08 `FAIL` → `PASS`）**：完整修复 CBOR float32/float64 截断越界、非法 UTF-8 异常、不可哈希与重复 CBOR Map 键（RFC 8949 §5.6）、布尔时间戳绕过、protected/unprotected 冲突 `alg` 头以及 CLI 畸形输入退出码，并新增 6 项对抗回归断言全部通过。
- **审计工具加固（P05/P06/P07/P10）**：统一修复带尾随注释的引号 `.env` 解析与缺失 `hostname` 的畸形 URL 校验；补齐 P05 逗号通配 CORS/空 OIDC 密钥/回退键名、P06 缺失 SECRET_KEY 与 `|` 分隔多模块 DOCKER_MODS、P10 非有限/非正 `MAX_ASSET_SIZE_MB` 校验。
- **交互工作室与实验图表修正（P02/P03/P04/P11/P12/P13/P15）**：修复 P02 单支/双支动态标签与 P03/P04 “穷举求解”文案；P11 斐波那契表动态扩展；P15 统一空模式边界护栏；P12/P13/P15 图表柱顶标签上移至误差棒上方并经视觉复验确认零遮挡。

## 环境限制诚实记录

- **无出站网络**：沙盒 VM 无法直接执行 `git push` 推送至 `github.com/juglanshutao-sudo/gemini-random`，已生成完整本地 Git Bundle、源码压缩包与目录供本地一键同步。
- **无 Headless Chromium**：前端交互页面（P01–P04, P09, P14）通过 Node JS 语法校验与独立数值/穷举验证脚本完成功能与数学精度核验，未进行无头浏览器截图渲染。
