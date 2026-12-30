# Gemini Random 自主研发实验室 — Batch 48（`20261231-gem-48t9`）验收报告

- **批次号**：`20261231-gem-48t9`（标签 `gem48t9`，工作分支 `batch/20261231-gem-48t9`）
- **完成规模**：16/16 全新项目（累计 **768/768** 项，覆盖 Batch 1—48，与历史 752 项零主题重叠）
- **硬配额达标**：探索研发 **4/4**（每项 3 名独立评审，12 种子 `4801..4812`，0/12 下界截断）、真实需求证据 **5/4**、独立评审总计 **24 份**（3 名只读子智能体并行审计）、每项目 ≥3 项真实权威参照
- **沙箱诚实声明**：当前沙箱无出站互联网（`git push` 无法直连远端，已完整保留本地提交与 `.bundle` 归档），无 Headless Chromium（前端以 `node --check`/VM 逻辑单测及 Python 数值验证器检验，4 幅基准图表均已视觉复核无重叠）。

## 16 项交付总表

| 槽位 | 项目 ID | 名称 | 类型 | 独立评审 | 探索官方结论 |
|---|---|---|---|---:|---|
| P01 | `witch-of-agnesi-curve-studio--gem48t9--p01` | Witch of Agnesi 阿涅西女巫三次代数曲线交互几何工作室 | 常规 | 1 | — |
| P02 | `fish-curve-parametric-studio--gem48t9--p02` | Fish Curve 鱼形参数曲线交互几何工作室 | 常规 | 1 | — |
| P03 | `geradeweg-4x4-loop-puzzle-lab--gem48t9--p03` | Geradeweg 4×4 直段定长单回路逻辑谜题实验室 | 常规 | 1 | — |
| P04 | `mid-loop-4x4-dot-puzzle-lab--gem48t9--p04` | Mid-Loop 4×4 中点圆点单回路逻辑谜题实验室 | 常规 | 1 | — |
| P05 | `dokploy-env-paas-sec-auditor--gem48t9--p05` | Dokploy 自托管 PaaS 平台 .env 生产安全配置审计器 | 需求 | 1 | — |
| P06 | `infisical-env-secrets-sec-auditor--gem48t9--p06` | Infisical 开源密钥管理平台 .env 生产安全配置审计器 | 需求 | 1 | — |
| P07 | `windmill-env-workflow-sec-auditor--gem48t9--p07` | Windmill 开源工作流编排平台 .env 生产安全配置审计器 | 需求 | 1 | — |
| P08 | `accept-encoding-rfc9110-negotiation-debugger--gem48t9--p08` | Accept-Encoding（RFC 9110）HTTP 内容压缩协商调试器 | 需求 | 1 | — |
| P09 | `liu-2004-chaos-attractor-lab--gem48t9--p09` | Liu（2004）双涡卷三维混沌吸引子动力学实验室 | 常规 | 1 | — |
| P10 | `litellm-env-proxy-sec-auditor--gem48t9--p10` | LiteLLM Proxy 开源大模型网关 .env 生产安全配置审计器 | 需求 | 1 | — |
| P11 | `gauss-hermite-vs-trapezoid-mc-unbounded-lab--gem48t9--p11` | Gauss-Hermite 求积 vs 截断梯形法、Simpson 与重要性采样无界积分探索实验 | 探索 | 3 | 有条件成立 |
| P12 | `lsqr-vs-cgls-normal-eq-illcond-lab--gem48t9--p12` | Golub-Kahan LSQR vs CGLS、正规方程与梯度下降病态最小二乘探索实验 | 探索 | 3 | 部分成立 |
| P13 | `bdf2-vs-rk4-trapezoid-stiff-ode-lab--gem48t9--p13` | BDF2 vs 隐式梯形法、RK4 与前向欧拉刚性 ODE 探索实验 | 探索 | 3 | 有条件成立 |
| P14 | `colpitts-oscillator-chaos-lab--gem48t9--p14` | Colpitts（1994）晶体管振荡器三维混沌吸引子动力学实验室 | 常规 | 1 | — |
| P15 | `amsgrad-vs-adam-rmsprop-sgd-nonconvex-lab--gem48t9--p15` | AMSGrad vs Adam、RMSProp 与动量 SGD 周期尖峰梯度探索实验 | 探索 | 3 | 部分成立 |
| P16 | `vp-tree-metric-nearest-search-engine--gem48t9--p16` | VP-Tree（Vantage-Point 树）欧氏度量空间精确 k-NN 剪枝检索引擎与基准器 | 常规 | 1 | — |

## 4 项探索研发项目 V3 核心统计结论（12 种子，配对 $t$ 检验 $df=11, t_{crit}=2.201$）

1. **P11 Gauss-Hermite 无界积分（`有条件成立`）**：等 21 次函数评估预算下，光滑解析被积函数 Gauss-Hermite（`-5.5814`）显著优于截断梯形（`-4.1097`, $t=-25.421$）、截断 Simpson（`-1.7922`, $t=-14.769$）与高斯重要性采样（`-0.6464`, $t=-21.054$）；非光滑折点+跳跃被积函数下退化为统计持平（`-1.3988` vs `-1.4126`, $t=+0.196$）。
2. **P12 Golub-Kahan LSQR 病态最小二乘（`部分成立`）**：等 120 轮矩阵向量乘（120 Av + 121 Aᵀu）下，中等条件数（$\kappa \sim 10^2$）LSQR（`-13.7326`，逼近 SVD `-13.7967`）显著击败 CGLS（`-12.1786`）、直接正规方程（`-12.4546`）与 BB-GD（`-0.6095`）；极端病态（$\kappa \sim 3\times 10^8$）下正规方程 Cholesky 7/12 失败，LSQR（`-0.2326`）显著优于 CGLS（`-0.2074`, $t=-3.189$）与 BB-GD（`-0.0650`, $t=-7.788$），对正规方程（`-0.1638`, $t=-0.681$）呈均值优势但未达显著。
3. **P13 BDF2 刚性 ODE 积分器（`有条件成立`）**：等 50 步（$h=0.04$）下，非刚性振荡中 RK4（`-4.8239`）与梯形法（`-2.1112`）显著优于 BDF2（`-1.5108`）；强刚性（$|h\lambda_1|\in[24,48]$）下 RK4 与前向欧拉 12/12 发散，L-稳定 BDF2（`-3.7982`）显著抑制 A-稳定梯形法（`-2.0546`, $t=-6.528$）的数值振铃。
4. **P15 AMSGrad 周期尖峰与非凸优化（`部分成立`）**：V3 采纳三名评审意见，修正 Regime B 为真非凸余弦势垒（$f''$ 下探至 $-2.2w_i<0$）、引入独立种子 4800 网格调优学习率与 RMSProp 偏置校正、Regime A 改用 Reddi 平均期望遗憾实现 0/12 截断。周期尖峰下 AMSGrad（`-0.9107`）显著胜过 Adam（`-0.7900`, $t=-11.698$）与 RMSProp（`-0.6604`, $t=-30.559$），但弱于调优动量 SGD（`-1.0121`, $t=+106.529$）；真非凸势垒下 AMSGrad（`-5.7606`）显著击败全部 3 项基线（Adam `-4.6041`、RMSProp `-4.4251`、SGD `-5.3313`）。

## V2 独立评审与 V3 关键修复摘录

- **P15（FAIL → V3 PASS）**：独立评审 #1 敏锐指出 V1 Regime B 二阶导恒正仍为强凸，独立评审 #3 指出固定学习率导致 Adam 震荡放大优势；V3 重构真非凸余弦势垒并引入独立调优种子 4800 与平均期望遗憾，结论诚实由 `成立` 修订为 `部分成立`。
- **P05/P06/P07/P10（PASS_WITH_FIXES → V3 PASS）**：独立评审 #2 发现共享 `.env` 解析器在含 `#` 密钥与带引号行尾注释时存在截断缺陷；V3 全面升级引号感知解析器、URL 密码 `unquote`、LiteLLM 顺序数字弱密钥与 `REDIS_URL` 审计、Dokploy 空密钥回退修复。
- **P16（PASS_WITH_FIXES → V3 PASS）**：独立评审 #2 发现重复距离点决胜顺序与暴力基线相反及维度未校验；V3 修正堆元为 `(-d, -node.idx)` 并补充重复点全等回归断言。
- **P02/P08/P09/P14/P12/P13（PASS_WITH_FIXES → V3 PASS）**：补齐 P02 鱼尾面积、修复 P08 重复 `q=` 返回 400 与隐式 identity 标签、调整 P09/P14 缩放消除画布裁剪、完善 P12/P13 统计标注与图表柱内排版并经视觉复检确认。
