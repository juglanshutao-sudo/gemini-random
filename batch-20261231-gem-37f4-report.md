# Gemini Random 自主研发实验室 — 第 37 批次（`20261231-gem-37f4`）验收报告

- **批次编号**：`20261231-gem-37f4`（标签 `gem37f4`，工作分支 `batch/20261231-gem-37f4`）
- **交付规模**：16/16 全新项目（与历史 576 项目零重叠；累计 **592/592**）
- **配额达标**：探索研发 4 个（≥4）、真实需求证据 5 个（≥4）、独立只读评审 24 人次（探索 3×4 + 普通 1×12）、每项目 ≥3 个真实权威参照
- **合规校验**：`validate_repo.py` 0 错误，`build_catalog.py` 592/592

## 项目总览

| 槽位 | 项目 ID | 名称 | 类别 | 类型 | 独立评审 | 官方结论 |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| P01 | `devils-curve-quartic-studio--gem37f4--p01` | Devil's Curve 恶魔四次曲线（极坐标与双纽环）工作室 | A | 普通研发 | 1 | — |
| P02 | `dumbbell-sextic-curve-studio--gem37f4--p02` | Dumbbell Curve 哑铃六次曲线解析面积与极值工作室 | A | 普通研发 | 1 | — |
| P03 | `numberlink-path-connect-puzzle-lab--gem37f4--p03` | Numberlink 4x4 全盘路径连线谜题实验室 | B | 普通研发 | 1 | — |
| P04 | `kuroshuto-cross-distance-puzzle-lab--gem37f4--p04` | Kuroshuto 4x4 十字距离涂黑谜题实验室 | B | 普通研发 | 1 | — |
| P05 | `airflow-cfg-pipeline-sec-auditor--gem37f4--p05` | Apache Airflow airflow.cfg 静态安全审计器 | C | 真实需求 | 1 | — |
| P06 | `gitlab-rb-omnibus-sec-auditor--gem37f4--p06` | GitLab Omnibus gitlab.rb 静态安全审计器 | C | 真实需求 | 1 | — |
| P07 | `cassandra-yaml-nosql-sec-auditor--gem37f4--p07` | Apache Cassandra cassandra.yaml 静态安全审计器 | C | 真实需求 | 1 | — |
| P08 | `content-disposition-nosniff-header-debugger--gem37f4--p08` | Content-Disposition 与 nosniff 下载安全响应头调试器 | C | 真实需求 | 1 | — |
| P09 | `sprott-k-1994-chaos-attractor-lab--gem37f4--p09` | Sprott K (1994) 混沌吸引子 RK4 动力学实验室 | A | 普通研发 | 1 | — |
| P10 | `milvus-yaml-vectordb-sec-auditor--gem37f4--p10` | Milvus milvus.yaml 向量数据库静态安全审计器 | C | 真实需求 | 1 | — |
| P11 | `gmres-bicgstab-cg-nonsym-solver-lab--gem37f4--p11` | 非对称线性方程组 Krylov 求解器（GMRES/BiCGSTAB/NormalEq-CG/Richardson）12 种子对照实验室 | D | 探索研发 | 3 | 成立 |
| P12 | `smote-undersample-classweight-imbal-lab--gem37f4--p12` | 极端类别不平衡（1:19）重采样与代价敏感学习（SMOTE/欠采样/类别权重）12 种子对照实验室 | D | 探索研发 | 3 | 部分成立 |
| P13 | `kalman-alpha-beta-lowpass-tracking-lab--gem37f4--p13` | 一维机动目标滤波跟踪（Kalman-CV / Alpha-Beta / EMA / Raw）12 种子对照实验室 | D | 探索研发 | 3 | 有条件成立 |
| P14 | `sprott-l-1994-chaos-attractor-lab--gem37f4--p14` | Sprott L (1994) 恒定散度混沌吸引子 RK4 实验室 | A | 普通研发 | 1 | — |
| P15 | `thompson-ucb-egreedy-nonstat-bandit-lab--gem37f4--p15` | 突变非平稳多臂老虎机（UCB1/Discounted-UCB/SW-TS/EpsGreedy）12 种子对照实验室 | D | 探索研发 | 3 | 已否证 |
| P16 | `dinic-maxflow-mincut-graph-engine--gem37f4--p16` | Dinic 最大流与最小割核心算法引擎（迭代 DFS + 当前弧优化） | E | 普通研发 | 1 | — |

## 探索研发 12 种子统计结论（df=11, t_crit=2.201）
- **P11 非对称线性求解器（`成立`）**：GMRES 仅需 19.25 次 MatVec，显著优于 BiCGSTAB（26.92, t=-23.000）与 NormalEq-CG（29.67, t=-36.222），Richardson 为 110.25（均值 cond(A)=2.29）。
- **P12 1:19 类别不平衡（`部分成立`）**：SMOTE 在 F1@0.5（0.3664）显著胜出 ClassWeight（0.2876, t=+9.415）与 Plain-LR（0.1269, t=+11.221），但阈值无关 PR-AUC 四法持平（0.4364–0.4448；SMOTE vs ClassWeight t=+1.449, vs Plain-LR t=-1.259 均不显著）。
- **P13 一维机动目标滤波（`有条件成立`）**：Kalman-CV（RMSE 0.7897）显著优于 EMA（1.0604, t=-5.645），但因稳态增益收敛偏低（α≈0.082）在正弦机动下滞后于 Alpha-Beta（0.6923, t=+2.435）。
- **P15 突变非平稳老虎机（`已否证`）**：平稳 UCB1 累积遗憾最低（119.90），显著优于 SW-TS（183.84, t=+9.607）与 Discounted-UCB（277.50, t=+22.115）；因阶段切换提升低拉动臂且短遗忘窗持续过度探索。

## 环境限制如实记录
- 沙箱无外网出口，暂无法直接 `git push` 至远端 GitHub，已保留完整本地 Git 归档包供本地推送。
- 沙箱未安装 Headless Chromium，HTML 交互应用通过 Node `vm.Script` 静态/语法验证，4 幅探索基准图表均经真实视觉检查无文字遮挡。
