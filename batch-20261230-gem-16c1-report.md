# Gemini Random 自主研发批次 16（`20261230-gem-16c1`）验收报告

- **目标仓库**：`juglanshutao-sudo/gemini-random`
- **工作分支**：`batch/20261230-gem-16c1` → 合并至 `main`
- **批次配额**：16/16 全新零重叠项目（累计 **256/256** 项目）、4 个探索研发项目、5 个含真实需求证据项目、24 份独立只读评审（累计 **384** 份独立评审）、每项目 ≥ 3 份真实权威参照。

## 项目总表

| 槽位 | 项目目录 | 类别 | 属性/结论 | 独立评审数 | 状态 |
|---|---|---|---|---|---|
| P01 | `ulam-prime-spiral-studio--gem16c1--p01` | A | 普通 | 1 | V3 已完成 |
| P02 | `circle-inversion-mobius-studio--gem16c1--p02` | A | 普通 | 1 | V3 已完成 |
| P03 | `hex-board-connection-arena--gem16c1--p03` | B | 普通 | 1 | V3 已完成 |
| P04 | `kenken-calcudoku-solver-lab--gem16c1--p04` | B | 普通 | 1 | V3 已完成 |
| P05 | `haproxy-cfg-sec-auditor--gem16c1--p05` | C | 真实需求 | 1 | V3 已完成 |
| P06 | `envoy-proxy-sec-lint--gem16c1--p06` | C | 真实需求 | 1 | V3 已完成 |
| P07 | `caddyfile-sec-policy-lint--gem16c1--p07` | C | 真实需求 | 1 | V3 已完成 |
| P08 | `cidr-ip-route-lpm-debugger--gem16c1--p08` | C | 真实需求 | 1 | V3 已完成 |
| P09 | `driven-duffing-oscillator-poincare--gem16c1--p09` | D | 普通 | 1 | V3 已完成 |
| P10 | `cargo-toml-lock-sec-lint--gem16c1--p10` | D | 真实需求 | 1 | V3 已完成 |
| P11 | `kmp-vs-boyer-moore-horspool-lab--gem16c1--p11` | E | 探索（部分成立） | 3 | V3 已完成 |
| P12 | `dijkstra-vs-bellman-ford-spfa-lab--gem16c1--p12` | E | 探索（部分成立） | 3 | V3 已完成 |
| P13 | `rk4-vs-verlet-symplectic-drift-lab--gem16c1--p13` | E | 探索（部分成立） | 3 | V3 已完成 |
| P14 | `blackbody-planck-wien-lab--gem16c1--p14` | F | 普通 | 1 | V3 已完成 |
| P15 | `bootstrap-vs-normal-ci-skew-lab--gem16c1--p15` | E | 探索（部分成立） | 3 | V3 已完成 |
| P16 | `bloomier-perfect-hash-mphf-engine--gem16c1--p16` | G | 普通 | 1 | V3 已完成 |

## 探索研发项目实测与诚实结论（零移动靶心）

1. **P11 字符串匹配（`string_match_lab.py`）— `部分成立`**：H1 随机英文集（Σ=26）BMH 较 KMP 降 91.35%、较 Naive 降 91.39%（成立）；预注册 H2（`P='a'*31+'b'`）因 BMH 从右向左匹配首步即失配，BMH 仅 `1.0 ops/char`（KMP `2.0024`），按原预注册已否证；V3 补充诊断用例 `P='b'+'a'*31` 实证 BMH 退化至 `31.915 ops/char`（KMP `1.0026`）。
2. **P12 单源最短路（`shortest_path_lab.py`）— `部分成立`**：H2 对抗图中 SPFA 达 `81.29×` Dijkstra（远超 ≥3.0× 成立）；H1 稀疏随机图中 Dijkstra/Dial `1.0×E`、SPFA `1.647×E` 均达标，但早停 Bellman-Ford 为 `8.92×` Dijkstra（低于 ≥10× 门槛）。
3. **P13 哈密顿辛积分器（`integrator_drift_lab.py`）— `部分成立`**：V3 修复自测失败并将步数严格对齐至预注册 `50,000` 步后，H2 短时精度 RK4 优于 Verlet `167.34×`（成立），RK4/Yoshida-4 漂移比升至 `111.5×`（跨过 100×），但 Yoshida-4 在 `dt=0.05` 近日点振荡振幅 `2.423e-4` 仍高于 `1e-4` 门槛。
4. **P15 偏态小样本置信区间（`ci_coverage_skew_lab.py`）— `部分成立`**：H2 Exponential(1) 下 Bootstrap-t `93.94%` 落入 `[92.5%, 97.5%]` 且与 BCa（`90.81%`）均优于 Percentile（`90.36%`）（成立）；H1 Lognormal(0,1) n=20 下 Normal-t `86.03% ≤ 88%` 且 Bootstrap-t 增益 `+5.05 pp ≥ 4.0 pp`，但 Bootstrap-t 绝对覆盖率 `91.08%` 略低于 `≥92%`（差 `0.92 pp`）。

## 关键 V2→V3 独立评审修复摘要

- **CRITICAL 修复**：P04 替换 0 解死题为经穷举验证唯一解的 4×4 乘除法 KenKen；P08 根除 `innerHTML` DOM XSS 漏洞并补齐重叠前缀 Lint；P13 修复 `self_test` 失败并对齐 50,000 步。
- **MAJOR 修复**：P03 增加 AI 一步必胜短路；P05/P06/P07/P10 全面强化配置解析作用域、注释/引号处理与安全规则覆盖；P16 修复空键集 `lookup()` 崩溃、Elias-Gamma(d+1) 编码与换种回退。
- **环境限制诚实记录**：沙箱 VM 无外网（无法直接 `git push`），且无 Headless Chromium（前端应用以 Node.js `vm.Script` 语法与核心函数运行时验证，4 张探索图表均经图像视觉核验）。
