# Batch 20261231-gem-43n4 验收报告

- **批次号**：`20261231-gem-43n4`（标签 `gem43n4`，分支 `batch/20261231-gem-43n4`）
- **状态**：已完成（16/16，累计全仓库 688/688）
- **配额核验**：16 个全新零重叠项目 | 探索研发 4 个（≥4） | 真实需求证据 5 个（≥4） | 独立评审 24 份（探索 4×3 + 普通 12×1）
- **环境说明**：全部 Python 单测、数值基准实验、Node `vm` 语法检查与 Matplotlib 图表视觉复核均在本地沙盒真实执行；沙盒无 Headless Chromium 浏览器截图及外网直连 `git push` 能力，已诚实记录并打包完整本地 Git Bundle 与源码归档。

## 16 项目交付总览

| 槽位 | 项目编号 | 项目名称 | 类别 | 探索 | 真实需求 | 评审数 | 官方结论 |
|---|---|---|---|---|---|---|---|
| P01 | `duerer-shell-conchoid-curve-studio--gem43n4--p01` | 丢勒贝壳线（Dürer's Shell Curve）四次代数曲线工作室 | A | 否 | 否 | 1 | — |
| P02 | `scarabeus-1892-sextic-curve-studio--gem43n4--p02` | 圣甲虫曲线（Scarabeus, 1892）六次极坐标几何工作室 | A | 否 | 否 | 1 | — |
| P03 | `mochikoro-4x4-white-rect-puzzle-lab--gem43n4--p03` | Mochikoro（麻糬方格）4×4 白色矩形逻辑谜题实验室 | B | 否 | 否 | 1 | — |
| P04 | `magnets-4x4-polarity-puzzle-lab--gem43n4--p04` | Magnets（磁铁极性）4×4 多米诺约束谜题实验室 | B | 否 | 否 | 1 | — |
| P05 | `jellyfin-network-xml-sec-auditor--gem43n4--p05` | Jellyfin network.xml 媒体服务器网络配置安全审计器 | C | 否 | 是 | 1 | — |
| P06 | `outline-env-wiki-kb-sec-auditor--gem43n4--p06` | Outline 团队知识库 .env 生产安全配置审计器 | C | 否 | 是 | 1 | — |
| P07 | `nocodb-env-spreadsheet-db-sec-auditor--gem43n4--p07` | NocoDB 无代码数据库平台 .env 安全配置审计器 | C | 否 | 是 | 1 | — |
| P08 | `reporting-endpoints-nel-header-debugger--gem43n4--p08` | Reporting-Endpoints 与 NEL 浏览器遥测响应头安全调试器 | C | 否 | 是 | 1 | — |
| P09 | `windmi-1999-magnetosphere-chaos-lab--gem43n4--p09` | WINDMI（1999）地球磁层亚暴混沌动力学实验室 | A | 否 | 否 | 1 | — |
| P10 | `paperless-ngx-env-dms-sec-auditor--gem43n4--p10` | Paperless-ngx 文档管理系统 .env 安全审计器 | C | 否 | 是 | 1 | — |
| P11 | `pade-rational-vs-taylor-approx-lab--gem43n4--p11` | Padé [4/4] 有理逼近 vs 多项式与样条（9 自由度）探索实验 | D | 是 | 否 | 3 | 有条件成立 |
| P12 | `levmar-gauss-newton-nonlinear-lsq-lab--gem43n4--p12` | Levenberg-Marquardt vs Gauss-Newton 非线性最小二乘探索实验 | D | 是 | 否 | 3 | 部分成立 |
| P13 | `tanh-sinh-double-exp-quad-lab--gem43n4--p13` | Tanh-Sinh 双指数积分 vs 经典开型求积规则探索实验 | D | 是 | 否 | 3 | 有条件成立 |
| P14 | `hindmarsh-rose-1984-bursting-chaos-lab--gem43n4--p14` | Hindmarsh-Rose（1984）神经元簇发放混沌动力学实验室 | A | 否 | 否 | 1 | — |
| P15 | `arnoldi-krylov-expm-action-lab--gem43n4--p15` | Arnoldi Krylov 矩阵指数作用 exp(tA)v vs 缩放泰勒与 RK4 探索实验 | D | 是 | 否 | 3 | 成立 |
| P16 | `gale-shapley-stable-matching-engine--gem43n4--p16` | Gale-Shapley 延迟接受稳定匹配引擎与阻塞对验证器 | E | 否 | 否 | 1 | — |

## 探索研发项目 V3 复验摘要（12 种子 `4301..4312`，0 截断）

1. **P11（Padé [4/4] vs 多项式/样条，9 DOF）**：官方结论 **`有条件成立`**。近极点亚纯区间 3/3 显著胜出（vs Taylor $t=-106.81$、vs Chebyshev $t=-35.29$、vs 样条 $t=-88.58$），整函数区间 0/3（Chebyshev 占优）；0/12 截断，明确标注局部导数 vs 节点采样预言机差异。
2. **P12（Levenberg-Marquardt vs Gauss-Newton & GD）**：官方结论 **`部分成立`**。V3 修复裁剪对称性、追加残差评估计数并修正条件数倒置（病态中位 $\kappa=220336$ vs 良态 $\kappa=35.8$）；病态 10 Jac 预算胜 2/3（胜 Pure GN $t=-13.87$ 与 GD $t=-25.80$，Damped GN 以 24.0 次残差评估略优于 LM 21.0 次），良态 3 Jac 预算胜 1/3，0/12 截断。
3. **P13（Tanh-Sinh 双指数积分 vs 开型求积规则）**：官方结论 **`有条件成立`**。V3 将闭型 Simpson 替换为严格开型 Fejér 第一规则并缩放 $t_{\max}$、提高光滑振荡频率消除截断；端点奇异 33 次评估 3/3 显著胜出（平均误差 $-6.24$ vs Gauss-Legendre $-1.02$、Fejér $-1.38$、中点 $-0.46$），光滑振荡 11 次评估 0/3，0/12 截断。
4. **P15（Arnoldi Krylov `exp(tA)v` vs 缩放泰勒与 RK4）**：官方结论 **`成立`**。V3 将代数等价于 4 步 RK4 的 4×4 缩放泰勒替换为真正独立的 2×8 缩放泰勒；16 次矩阵向量乘预算下，对流主导（$-2.78$ vs $+1.90/+3.02/+0.03$）与反对称振荡（$-6.18$ vs $-1.83/-2.41/-1.30$）双区间均 3/3 显著胜出且 0/12 截断（同时如实说明 $n=80$ 时的 `expm(tH)` 额外开销）。
