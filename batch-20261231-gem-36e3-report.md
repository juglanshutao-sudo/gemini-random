# 批次验收报告：20261231-gem-36e3（Batch 36）

- **状态**: 已完成（16/16，累计 576/576）
- **分支**: `batch/20261231-gem-36e3`
- **配额核验**: 探索研发项目 **4/4**（`P11`/`P12`/`P13`/`P15`，各 3 名独立评审）、真实需求证据项目 **5/4**（`P05`/`P06`/`P07`/`P08`/`P10`）、独立评审总数 **24 人次**、每项目 ≥ 3 条真实权威参照。
- **环境限制诚实记录**: 沙盒无外网 `git push` 与无 Headless Chromium，HTML 应用已通过 Node `vm.Script` 语法校验与 Python 数值/唯一解验证；4 张探索基准图已通过 `view_file` 完成视觉检查并修复误差棒标签重叠。

## 探索研发官方结论（12 种子 `3601..3612`，双侧 `t_crit=2.201, df=11`）

| 槽位 | 项目 | 官方结论 | 关键实测摘要 |
|---|---|---|---|
| P11 | `jacobi-gs-sor-cg-linear-solver-lab--gem36e3--p11` | **已否证** | 近对角优势 SPD（实际均值 `cond(A)≈1.85`）上 Gauss-Seidel `6.42` 迭代优于 CG `8.00`（`t=+10.652`），`SOR(1.35)` 过松弛至 `14.92` |
| P12 | `bagging-rf-adaboost-gbdt-ensemble-lab--gem36e3--p12` | **有条件成立** | 20% 噪声下 GBDT（`0.6215`）与 AdaBoost（`0.6208`）显著胜 Bagging（`0.5576`），二者之间无显著差异（`t=0.051`） |
| P13 | `savgol-movingavg-ema-median-denoise-lab--gem36e3--p13` | **部分成立** | 高斯噪声下 MovingAvg（`0.0948`）优于 SavGol（`0.1262`），6% 脉冲噪声下 Median（`0.1318`）碾压 SavGol（`0.5166`） |
| P15 | `platt-temp-histbin-calibration-lab--gem36e3--p15` | **部分成立** | Platt（ECE `0.0549`）显著胜未校准（`0.1465, t=-14.82`），但 ECE 上与 TempScale（`0.0593`）/HistBin（`0.0597`）无显著差异（V3 补齐 Brier 检验） |

## 16 项目清单一览

| 槽位 | 项目 ID | 分类 | 独立评审 | 结论 |
|---|---|---|---|---|
| P01 | `cayley-sextic-curve-studio--gem36e3--p01` | A | 1 | PASS (V3) |
| P02 | `ranunculoid-epicycloid-curve-studio--gem36e3--p02` | A | 1 | PASS (V3) |
| P03 | `renban-region-latin-puzzle-lab--gem36e3--p03` | B | 1 | PASS (V3) |
| P04 | `tasquare-square-clue-puzzle-lab--gem36e3--p04` | B | 1 | PASS (V3) |
| P05 | `sonarqube-properties-sec-auditor--gem36e3--p05` | C | 1 | PASS (V3) |
| P06 | `neo4j-conf-graphdb-sec-auditor--gem36e3--p06` | C | 1 | PASS (V3) |
| P07 | `loki-yaml-log-sec-auditor--gem36e3--p07` | C | 1 | PASS (V3) |
| P08 | `clear-site-data-referrer-header-debugger--gem36e3--p08` | C | 1 | PASS (V3) |
| P09 | `sprott-i-1994-chaos-attractor-lab--gem36e3--p09` | A | 1 | PASS (V3) |
| P10 | `oauth2-proxy-cfg-sec-auditor--gem36e3--p10` | C | 1 | PASS (V3) |
| P11 | `jacobi-gs-sor-cg-linear-solver-lab--gem36e3--p11` | D | 3 | 已否证 |
| P12 | `bagging-rf-adaboost-gbdt-ensemble-lab--gem36e3--p12` | D | 3 | 有条件成立 |
| P13 | `savgol-movingavg-ema-median-denoise-lab--gem36e3--p13` | D | 3 | 部分成立 |
| P14 | `sprott-j-1994-chaos-attractor-lab--gem36e3--p14` | A | 1 | PASS (V3) |
| P15 | `platt-temp-histbin-calibration-lab--gem36e3--p15` | D | 3 | 部分成立 |
| P16 | `biconnected-articulation-bridge-engine--gem36e3--p16` | E | 1 | PASS (V3) |
