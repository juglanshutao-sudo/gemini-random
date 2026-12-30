# Gemini Random 自主研发实验室 — 第 15 批次验收报告（`20261230-gem-15b4`）

- **批次编号**：`20261230-gem-15b4`（标签 `gem15b4`，工作分支 `batch/20261230-gem-15b4`）
- **目标仓库**：`juglanshutao-sudo/gemini-random`（累计 15 批次 / **240/240** 项目，零重叠）
- **配额达标**：16/16 全新项目 | 4/4 探索研发（≥4） | 5/5 真实需求证据（≥4） | 48+ 权威参照（每项目 ≥3） | 24 份独立只读子智能体评审（4×3 + 12×1）
- **质量与合规**：11/11 Python 自测与数值验证通过、7/7 HTML 语法与 Node.js 运行时验证通过、4/4 探索图表视觉检查通过、`validate_repo.py` 0 错误。

## 一、16 个项目总览

| 槽位 | 项目编号 | 分类 | 类型 | 独立评审 | 官方结论 | 状态 |
|---|---|---|---|---:|---|---|
| P01 | `apollonian-gasket-circle-studio--gem15b4--p01` | A | 普通研发 | 1 | — | 已完成 (V3) |
| P02 | `hilbert-moore-spacefilling-studio--gem15b4--p02` | A | 普通研发 | 1 | — | 已完成 (V3) |
| P03 | `dots-and-boxes-chain-arena--gem15b4--p03` | B | 普通研发 | 1 | — | 已完成 (V3) |
| P04 | `nonogram-picross-solver-lab--gem15b4--p04` | B | 普通研发 | 1 | — | 已完成 (V3) |
| P05 | `ansible-playbook-sec-lint--gem15b4--p05` | C | 真实需求 | 1 | — | 已完成 (V3) |
| P06 | `mongodb-conf-sec-auditor--gem15b4--p06` | C | 真实需求 | 1 | — | 已完成 (V3) |
| P07 | `csp-header-policy-lint--gem15b4--p07` | C | 真实需求 | 1 | — | 已完成 (V3) |
| P08 | `cron-next-fire-validator--gem15b4--p08` | C | 真实需求 | 1 | — | 已完成 (V3) |
| P09 | `coupled-pendulum-normal-modes--gem15b4--p09` | D | 普通研发 | 1 | — | 已完成 (V3) |
| P10 | `npm-package-lock-sec-lint--gem15b4--p10` | D | 真实需求 | 1 | — | 已完成 (V3) |
| P11 | `count-min-vs-heavy-hitters-lab--gem15b4--p11` | E | 探索研发 | 3 | 有条件成立 | 已完成 (V3) |
| P12 | `thompson-vs-ucb1-bandit-lab--gem15b4--p12` | E | 探索研发 | 3 | 部分成立 | 已完成 (V3) |
| P13 | `huffman-vs-ans-entropy-lab--gem15b4--p13` | E | 探索研发 | 3 | 成立 | 已完成 (V3) |
| P14 | `bragg-xray-diffraction-lab--gem15b4--p14` | F | 普通研发 | 1 | — | 已完成 (V3) |
| P15 | `mann-whitney-vs-welch-power-lab--gem15b4--p15` | E | 探索研发 | 3 | 有条件成立 | 已完成 (V3) |
| P16 | `aho-corasick-automaton-engine--gem15b4--p16` | G | 普通研发 | 1 | — | 已完成 (V3) |

## 二、4 个探索研发项目 V3 实测与结论（3/3 全票一致，严禁事后改阈值）

| 项目 | 核心对照基线 | V3 关键实测指标（12 种子） | 官方结论 |
|---|---|---|---|
| **P11** 流式重击手素描 | CM-Std vs CM-CU vs Count Sketch vs Space-Saving (4,096 B `int32`) | Zipf Top-50：CM-CU 降误差 **99.76%**，Space-Saving 误差 **0.17%**；均匀流偏差：Count Sketch **-0.45**，CM-Std **+172.21**，Space-Saving **+190.0**（已注记键+计数内存对等条件） | **有条件成立** |
| **P12** 多臂伯努利老虎机 | Thompson vs KL-UCB vs UCB1 vs ε-Greedy(0.1)（配对 CRN） | 标准 10 臂：TS 较 UCB1/ε-Greedy 降遗憾 **80.07% / 69.60%**，KL-UCB 较 UCB1 降 **56.68%** 但较 ε-Greedy 仅降 **33.94%**（<65% 未达）；近距难例（Δ=0.05）：TS 较 UCB1 降 **32.51%**（达标），但末千步最优臂比例 **62.80%**（<70% 未达） | **部分成立** |
| **P13** 无损熵编码冗余 | Static Huffman vs 12-bit rANS vs Shannon H vs Fixed-Width | 偏斜 4 符号：rANS 冗余 **0.0014 bps**（≤0.03），较 Huffman 减体 **34.76%**（≥20%）；16 符号 Zipf：rANS 冗余 **0.0014 bps**，较 Huffman（0.0519 bps）缩减冗余缺口 **97.30%**（≥60%）；12/12 种子无损往返验证通过 | **成立** |
| **P15** 双样本假设检验 | Student t vs Welch t vs Mann-Whitney U vs Permutation（12×500 试次） | 重尾 t(df=2) δ=1.0：MWU 功效 **74.72%**（贴近 75% 边界），领先 Welch（44.32%）**+30.40 pp**；异方差零假设：Student t 一类错误膨胀至 **22.90%**，仅 Welch 稳定在 **4.85%**（MWU **13.98%**，Permutation **22.47%**） | **有条件成立** |

## 三、V2 独立评审 → V3 关键修复摘要
- **几何与物理（P01/P02/P09/P14）**：P01 修复初始笛卡尔切触选根并验证 4/4 整数曲率预设残差 `<1e-6`；P02 增加手动拖动暂停动画与 Moore 闭环首尾连边；P09 将视觉弹簧移至 1.0L 摆球并改为刷新率无关时间步；P14 引入精确立方多重度 `m_hkl` 与洛伦兹-偏振强度模型。
- **博弈与求解（P03/P04）**：P03 清理重置残留定时器并加入残局 Double-Cross 牺牲策略；P04 新增真正约束传播行求解单步推演（3 谜题 0 矛盾）。
- **工程安全审计（P05/P06/P07/P08/P10/P16）**：P05 实现按 play/task 作用域追踪 `become_user` 与内联参数检查；P06 消除重复告警并修复行内注释截断节头；P07 扩展 `script-src-elem/attr`、8 位 nonce 门槛与 Report-Only 提示；P08 启用严格十进制校验与 45 年闰日窗口；P10 支持 lockfile v1 递归、严格 SRI 正则与 `peerDependencies`；P16 将急切输出复制重构为真 $O(M)$ 空间字典后缀链（200 嵌套前缀仅 201 状态）。

## 四、环境限制如实记录
- 当前沙箱 VM 禁用外网且浏览器端 GitHub 网页上传受安全策略限制，无法直接执行 `git push`；完整源码包、Git Bundle（含 `main` 与 `lab/coordination` 全历史）及交互式目录均已本地打包交付，可在本地执行 2 行 `git bundle` 命令直接同步至 `juglanshutao-sudo/gemini-random`。
- 沙箱未安装 Headless Chromium，HTML 应用已通过 Node.js `vm.Script` 语法校验与运行时算法/边界断言验证，4 个探索研发图表均已通过视觉检查。
