# Gemini Random 自主研发实验室 — 第 35 批次验收报告（`20261231-gem-35d2`）

- **批次号**：`20261231-gem-35d2`（标识 `gem35d2`，工作分支 `batch/20261231-gem-35d2`）
- **配额达标**：16 个全新零重叠项目（累计 **560/560**），含 4 个探索研发项目（`P11`/`P12`/`P13`/`P15`，各 3 名独立评审）、5 个真实需求项目（`P05`/`P06`/`P07`/`P08`/`P10`）、每项目 $\ge 3$ 项权威参照，本批总计 24 份独立评审（累计 840 份）。
- **合规校验**：`validate_repo.py` 560 个项目 0 错误。

## 16 项目交付清单

| 槽位 | 项目编号 | 类别 | 类型 / 结论 | 独立评审 | 状态 |
| :--- | :--- | :--- | :--- | :---: | :--- |
| P01 | `cornoid-sextic-curve-studio--gem35d2--p01` | A | 普通项目 | 1 | 已完成 (V3) |
| P02 | `scarabaeus-sextic-curve-studio--gem35d2--p02` | A | 普通项目 | 1 | 已完成 (V3) |
| P03 | `yinyang-2x2-connectivity-puzzle-lab--gem35d2--p03` | B | 普通项目 | 1 | 已完成 (V3) |
| P04 | `makaro-arrow-region-puzzle-lab--gem35d2--p04` | B | 普通项目 | 1 | 已完成 (V3) |
| P05 | `keycloak-conf-iam-sec-auditor--gem35d2--p05` | C | 真实需求 | 1 | 已完成 (V3) |
| P06 | `minio-env-s3-sec-auditor--gem35d2--p06` | C | 真实需求 | 1 | 已完成 (V3) |
| P07 | `gitea-app-ini-sec-auditor--gem35d2--p07` | C | 真实需求 | 1 | 已完成 (V3) |
| P08 | `cross-origin-coop-coep-header-debugger--gem35d2--p08` | C | 真实需求 | 1 | 已完成 (V3) |
| P09 | `sprott-g-1994-chaos-attractor-lab--gem35d2--p09` | A | 普通项目 | 1 | 已完成 (V3) |
| P10 | `opensearch-yml-cluster-sec-auditor--gem35d2--p10` | C | 真实需求 | 1 | 已完成 (V3) |
| P11 | `adagrad-rmsprop-adam-adamw-opt-lab--gem35d2--p11` | D | 探索研发 (部分成立) | 3 | 已完成 (V3) |
| P12 | `pca-fastica-nmf-separation-lab--gem35d2--p12` | D | 探索研发 (部分成立) | 3 | 已完成 (V3) |
| P13 | `isolation-forest-lof-zscore-anomaly-lab--gem35d2--p13` | D | 探索研发 (有条件成立) | 3 | 已完成 (V3) |
| P14 | `sprott-h-1994-chaos-attractor-lab--gem35d2--p14` | A | 普通项目 | 1 | 已完成 (V3) |
| P15 | `dbscan-kmeans-gmm-spectral-cluster-lab--gem35d2--p15` | D | 探索研发 (有条件成立) | 3 | 已完成 (V3) |
| P16 | `two-sat-tarjan-implication-engine--gem35d2--p16` | E | 普通项目 | 1 | 已完成 (V3) |

## 探索研发 12 种子统计结论（`seeds = 3501..3512`，配对 t 检验 $df=11$，$t_{crit}=2.201$）

- **P11（部分成立）**：各向异性稀疏梯度下 Adam（`-1.3305±0.7120`）显著优于 SGD-Momentum（`-0.3384±0.6132`，`t=-3.1611`，10/12），与 AdaGrad（`-1.1343±0.7902`）无显著差异（`t=-0.6004`）；耦合 L2 目标下 AdamW 显著劣于 Adam（两场景 `t=+5.7292` 与 `+7.9773`），各向同性噪声下 AdaGrad 最优（`-1.5799±0.2356`）。
- **P12（部分成立）**：V3 采纳 3 名独立评审一致意见将结论从「成立」诚实降级为「部分成立」——有符号非高斯混合中 FastICA（`0.9978±0.0011`）显著优于 PCA-SVD（`t=8.1020`, 12/12）与 NMF-MU（`t=10.5049`, 12/12）；稀疏非负混合中 NMF-MU（`0.8644±0.0678`）虽显著优于 PCA-SVD（`t=3.9042`, 10/12），但以 0/12 显著劣于 FastICA（`0.9988±0.0007`, `t=-6.8578`）。
- **P13（有条件成立）**：多模态变密度局部异常中 LOF（`0.9962±0.0038`）显著优于 Isolation-Forest（`0.8347±0.0249`, `t=23.2945`, 12/12）与 Mahalanobis（`0.5272±0.0651`, `t=24.0176`, 12/12）；强相关单峰高斯离轴异常中 Mahalanobis（`0.9983±0.0011`）显著优于 Z-Score（`t=22.7495`）、Isolation-Forest（`t=20.0390`）与 LOF（`t=3.4807`, 11/12）。
- **P15（有条件成立）**：非凸双月流形中 Spectral-RBF（`0.9428±0.0450`）与 DBSCAN（`0.7500±0.4523`）显著优于 K-Means++（`0.2471±0.0159`, `t=61.0934` 与 `3.9678`）；各向异性拉长高斯簇中 GMM-EM（`0.6684±0.4319`）显著优于 K-Means++（`t=5.1976`）、DBSCAN（`t=4.5349`）与 Spectral-RBF（`t=4.0503`）。

## 环境限制说明

本沙箱无外网访问权限（无法直接 `git push`）且未安装 Headless Chromium；所有前端代码均通过 Node `vm.Script` 校验与 Python 验证器核验，所有 Matplotlib 实验图表均经视觉复核无遮挡，并生成经 `git bundle verify` 验证的完整本地 Git 归档供本地同步推送。
