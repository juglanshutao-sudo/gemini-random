# Gemini Random 批次验收报告 — `20261231-gem-73v7` (Batch 73)

- **批次号**：`20261231-gem-73v7`（标签 `gem73v7`，工作分支 `batch/20261231-gem-73v7`）
- **完成时间**：2026-12-31T23:20:00+09:00
- **本批交付规模**：16/16 全新项目（与历史 Batches 1–72 共 1,152 个项目零重叠）
- **硬配额达标情况**：
  - 探索研发项目：**4 个**（P11/P12/P13/P15，各 12 种子可复现实验 + 配对 t 检验 `df=11, t_crit=2.201` + 3 名独立子智能体评审）
  - 真实需求证据项目：**5 个**（P05/P06/P07/P08/P10）
  - 权威参照：**每项目 ≥ 3 项真实参照**（共 48 项）
  - 独立评审总人次：**24 人次**（由 3 个并行独立子智能体真实审阅源码、实测结果与图表）
- **累计仓库规模**：**1,168 / 1,168 项目**（73 个批次，292 个探索项目，365 个真实需求项目，1,752 人次独立评审）

## 16 项交付清单

| 槽位 | 项目 ID | 名称 | 类型与评审 | 官方结论 | 状态 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| P01 | `archimedean-spiral-polar-studio--gem73v7--p01` | Archimedean Spiral (阿基米德螺线) 极坐标与解析弧长实验室 | 常规研发 (1 评审) | — | V3 已完成 |
| P02 | `pursuit-curve-mice-trajectory-studio--gem73v7--p02` | Pursuit Curve (正 n 边形追逐曲线 / Mice Problem) 轨迹实验室 | 常规研发 (1 评审) | — | V3 已完成 |
| P03 | `str8ts-4x4-compartment-puzzle-lab--gem73v7--p03` | Str8ts 4×4 连续数字舱室逻辑谜题与唯一解验证实验室 | 常规研发 (1 评审) | — | V3 已完成 |
| P04 | `numbrix-4x4-hamiltonian-path-puzzle-lab--gem73v7--p04` | Numbrix 4×4 正交哈密顿路径逻辑谜题与唯一解实验室 | 常规研发 (1 评审) | — | V3 已完成 |
| P05 | `homeassistant-yaml-iot-sec-auditor--gem73v7--p05` | Home Assistant (configuration.yaml) IoT 离线安全审计器 | 真实需求 (1 评审) | — | V3 已完成 |
| P06 | `zigbee2mqtt-yaml-iot-sec-auditor--gem73v7--p06` | Zigbee2MQTT (configuration.yaml) 离线安全配置审计器 | 真实需求 (1 评审) | — | V3 已完成 |
| P07 | `pihole-toml-dns-sec-auditor--gem73v7--p07` | Pi-hole v6 (pihole.toml) DNS 与管理面离线安全审计器 | 真实需求 (1 评审) | — | V3 已完成 |
| P08 | `jws-rfc7515-compact-sig-sec-debugger--gem73v7--p08` | JWS (RFC 7515) Compact Serialization 离线签名安全调试器 | 真实需求 (1 评审) | — | V3 已完成 |
| P09 | `vanderpol-forced-oscillator-chaos-lab--gem73v7--p09` | Forced Van der Pol (1927) 受迫弛豫振子混沌与李雅普诺夫实验室 | 常规研发 (1 评审) | — | V3 已完成 |
| P10 | `seafile-conf-cloud-sec-auditor--gem73v7--p10` | Seafile (seahub_settings.py) 自托管私有云 AST 离线安全审计器 | 真实需求 (1 评审) | — | V3 已完成 |
| P11 | `dual-pivot-quicksort-vs-classic-mergesort-heapsort-lab--gem73v7--p11` | Yaroslavskiy 双轴快排 vs 单轴快排 / 归并 / 堆排多分布比较计数探索实验 | 探索研发 (3 评审) | `有条件成立` | V3 已完成 |
| P12 | `fm-sketch-vs-linear-counting-exact-distinct-lab--gem73v7--p12` | Flajolet-Martin (PCSA) vs Linear Counting 与 KMV 等内存基数估计探索实验 | 探索研发 (3 评审) | `有条件成立` | V3 已完成 |
| P13 | `bndm-bitparallel-vs-kmp-bmh-naive-string-lab--gem73v7--p13` | BNDM 位并行字符串匹配 vs BMH / KMP / Naive 字符探测数探索实验 | 探索研发 (3 评审) | `有条件成立` | V3 已完成 |
| P14 | `brusselator-forced-chemical-chaos-lab--gem73v7--p14` | Forced Brusselator (1968) 受迫化学振荡器混沌与相空间实验室 | 常规研发 (1 评审) | — | V3 已完成 |
| P15 | `even-rodeh-vs-levenshtein-elias-gamma-delta-lab--gem73v7--p15` | Even-Rodeh 通用整数编码 vs Levenshtein / Elias Gamma / Delta 码长探索实验 | 探索研发 (3 评审) | `已否证` | V3 已完成 |
| P16 | `b-tree-order-t-ordered-index-engine--gem73v7--p16` | B-Tree (阶数 t) 有序索引引擎与全不变量模糊测试库 | 常规研发 (1 评审) | — | V3 已完成 |

## 探索研发项目核心实测与诚实结论

- **P11（双轴快排 vs 单轴/归并/堆排）— `有条件成立`**：12 种子（N=4000），在 `uniform_random`（54.8k vs 65.1k, t=-14.821）与 `few_unique_organpipe`（23.3k vs 55.3k, t=-17.927）下显著胜出，但在 `nearly_sorted` 下受端点选轴影响退化为 243.5k vs 54.3k（t=+6.867）。
- **P12（FM-PCSA vs Linear Counting / KMV 等内存 256B）— `有条件成立`**：低/中基数（D=500/4000）下 Linear Counting（1.42%/1.73%）显著优于 FM-PCSA（8.31%/9.41%）；高基数（D=25000）下 Linear Counting 12/12 种子位图饱和（误差 37.54%），FM-PCSA 保持 8.05%（t=-19.100）。V3 修复了 Panel 1 下误差棒 y<0 裁剪并在 `results.json` 记录饱和种子数。
- **P13（BNDM 位并行 vs BMH / KMP / Naive）— `有条件成立`**：在 `dna_4char`（5.29k vs 12.40k, t=-7.271）与 `periodic_adversarial`（29.94k vs BMH 446.05k, t=-2283.488; vs KMP 32.17k, t=-59.286）下字符探测数显著胜出；在 `ascii_random` 下 BMH（2.44k）略优于 BNDM（2.67k）。
- **P15（Even-Rodeh vs Levenshtein / Elias Gamma / Delta）— `已否证`**：在全部 3 种分布（`geometric_small`、`zipf_medium`、`heavy_tail_huge`）下 Even-Rodeh 平均码长均显著劣于 Elias Delta（t=+32.905 / +323.709 / +921.397），0/3 工况胜出，原假设被严格否证。

## V2 独立评审与 V3 实质修复汇总

本批 3 名并行独立评审员共指出 8 个项目的具体缺陷（P05/P06/P07/P08/P09/P10/P12/P14），已在 V3 全部完成源码级修复并复验通过：
1. **P05**：支持 `!env_var` 序列/映射节点防崩溃、检出数值硬编码凭据、`ipaddress` 拦截 `prefixlen <= 1` 超宽 CIDR。
2. **P06**：`urlparse` 严格校验主机名修复 `localhost.evil.com` 绕过、覆盖 `ws://`、支持字符串 `'true'`、`pan_id` 十六进制字符串与数值密码。
3. **P07**：正则解析端口尾部标志字母集合（修复 `443so` 误报与 `443s,80o` 漏报）、拦截 `rateLimit.count <= 0` 与缺失/空 `pwhash`。
4. **P08**：严格规范 Base64URL（拒绝 `mod 4 == 1` 与非零填充比特）、完整 RFC 7515 §4.1.11 `crit` 校验、`kid` 绝对路径检测与引号 HTML 转义。
5. **P09 / P14**：将周期窗口预设（μ=8.50 / ω=0.79）更正为 Benettin 实测 `λ₁ > 0` 的混沌参数（μ=8.56, λ₁=+0.00582；ω=0.83, λ₁=+0.01858）。
6. **P10**：升级为 `ast.walk` 全树遍历、支持字符串 `+` 拼接求值、`set` 型 `ALLOWED_HOSTS` 及 `DATABASES` 下标赋值密码检测。
7. **P12**：截断下误差棒防止 `y<0` 裁剪，记录 `linear_counting_saturated_seeds`，重跑并视觉复验图表通过。

## 环境诚实说明

- **GitHub 远端推送**：当前沙箱无 GitHub 写入凭据（PAT/SSH Key），无法直接执行 `git push`；已完整生成含全部提交历史的 Git Bundle 与本地一键同步命令，且严格隔离未向 `juglanshutao-sudo/codex-random` 写入任何文件。
- **前端渲染验证**：沙箱无 Headless Chromium，所有 HTML/JS 项目均通过 Node VM 逻辑回归测试与 Python 数值/求解器验证器实测验证。
