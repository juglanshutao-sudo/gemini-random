# Gemini Random 自主研发实验室 — 第 38 批次（`20261231-gem-38g5`）验收报告

- **批次编号**：`20261231-gem-38g5`（标签 `gem38g5`，工作分支 `batch/20261231-gem-38g5`）
- **交付规模**：16/16 全新项目（与历史 592 项目零重叠；累计 **608/608**）
- **配额达标**：探索研发 4 个（≥4）、真实需求证据 5 个（≥4）、独立只读评审 24 人次（探索 3×4 + 普通 1×12）、每项目 ≥3 个真实权威参照
- **合规校验**：`validate_repo.py` 0 错误，`build_catalog.py` 608/608

## 项目总览

| 槽位 | 项目 ID | 名称 | 类别 | 类型 | 独立评审 | 官方结论 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| P01 | `watt-curve-linkage-sextic-studio--gem38g5--p01` | Watt 瓦特连杆六次曲线（Watt's Curve）工作室 | A | 普通研发 | 1 | — |
| P02 | `cruciform-quartic-curve-studio--gem38g5--p02` | Cruciform 十字四次曲线（x²y²−a²x²−b²y²=0）工作室 | A | 普通研发 | 1 | — |
| P03 | `shakashaka-triangle-puzzle-lab--gem38g5--p03` | Shakashaka 4x4 三角矩形谜题实验室 | B | 普通研发 | 1 | — |
| P04 | `yin-yang-2x2-region-puzzle-lab--gem38g5--p04` | Yin-Yang 阴阳 4x4 双连通谜题实验室 | B | 普通研发 | 1 | — |
| P05 | `superset-config-bi-sec-auditor--gem38g5--p05` | Apache Superset superset_config.py AST 安全审计器 | C | 真实需求 | 1 | — |
| P06 | `sentry-yml-observability-sec-auditor--gem38g5--p06` | Self-Hosted Sentry config.yml 静态安全审计器 | C | 真实需求 | 1 | — |
| P07 | `arangodb-conf-multimodel-sec-auditor--gem38g5--p07` | ArangoDB arangod.conf 多模数据库静态安全审计器 | C | 真实需求 | 1 | — |
| P08 | `sec-fetch-set-cookie-header-debugger--gem38g5--p08` | Set-Cookie（__Host-/SameSite）与 Sec-Fetch-* CSRF 安全调试器 | C | 真实需求 | 1 | — |
| P09 | `sprott-m-1994-chaos-attractor-lab--gem38g5--p09` | Sprott M (1994) 恒定散度混沌吸引子 RK4 实验室 | A | 普通研发 | 1 | — |
| P10 | `temporal-yaml-workflow-sec-auditor--gem38g5--p10` | Temporal Server config.yaml 工作流引擎安全审计器 | C | 真实需求 | 1 | — |
| P11 | `lbfgs-adam-rmsprop-gd-rosenbrock-lab--gem38g5--p11` | 12 维非凸 Rosenbrock 优化器（L-BFGS/Adam/RMSProp/Momentum-GD）12 种子对照实验室 | D | 探索研发 | 3 | 成立 |
| P12 | `randomized-svd-power-lanczos-lowrank-lab--gem38g5--p12` | 含噪低秩矩阵恢复（RandSVD q=2/q=0 / 子空间迭代 / Exact-SVD）12 种子对照实验室 | D | 探索研发 | 3 | 成立 |
| P13 | `mcd-huber-tyler-sample-cov-est-lab--gem38g5--p13` | 杠杆异常值污染协方差估计（Fast-MCD/Huber-M/Tyler-M/Sample-Cov）12 种子对照实验室 | D | 探索研发 | 3 | 成立 |
| P14 | `sprott-n-1994-chaos-attractor-lab--gem38g5--p14` | Sprott N (1994) 混沌吸引子 RK4 实验室 | A | 普通研发 | 1 | — |
| P15 | `tv-chambolle-savgol-gaussian-denoise-lab--gem38g5--p15` | 一维阶跃边缘信号去噪（TV-Chambolle/中值/Savitzky-Golay/高斯）12 种子对照实验室 | D | 探索研发 | 3 | 成立 |
| P16 | `suffix-array-lcp-kasai-engine--gem38g5--p16` | 后缀数组（O(n log n) 基数倍增）与 Kasai O(n) LCP 核心字符串引擎 | E | 普通研发 | 1 | — |

## 探索研发 12 种子统计结论（df=11, t_crit=2.201）
- **P11 12 维 Rosenbrock 优化器（`成立`）**：等预算 300 次梯度评估下 L-BFGS 均值 log10(loss) -8.8498（9/12 收敛 <1e-6，3/12 落入经典局部极小值 ≈3.99），显著优于 Momentum-GD（-1.0562, t=-4.894）、RMSProp（+0.8115, t=-5.908）与 Adam（+0.9611, t=-5.979）。
- **P12 含噪低秩矩阵恢复（`成立`）**：RandSVD-q2 相对误差 0.31799，显著优于 RandSVD-q0（0.64985, t=-35.333）与 SubspaceIter-3（0.35787, t=-5.564），距 Exact-SVD（0.31569）仅差 0.00230，且提速约 15 倍（0.473 ms vs 7.170 ms, t=-8.824）。
- **P13 杠杆异常值协方差估计（`成立`）**：15% 偏移杠杆异常簇下 Fast-MCD 相对 Frobenius 误差 0.2801，显著优于 Huber-M（0.4535, t=-7.697）、Tyler-M（0.5186, t=-7.986）与 Sample-Cov（6.6944, t=-47.573）。
- **P15 一维阶跃信号去噪（`成立`）**：TV-Chambolle 全局 RMSE（0.1330）与阶跃边缘区 RMSE（0.2767）全面显著优于 Median-7（t=-27.084 / -10.794）、Savitzky-Golay（t=-50.557 / -36.904）与 Gaussian（t=-61.360 / -46.676）。

## 环境限制如实记录
- 沙箱无外网出口，暂无法直接 `git push` 至远端 GitHub，已保留完整本地 Git 归档包供本地推送。
- 沙箱未安装 Headless Chromium，HTML 交互应用通过 Node `vm.Script` 语法验证，4 幅探索基准图表均经真实视觉检查无文字遮挡。
