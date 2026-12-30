# 过离散计数回归多基线探索实验（OLS-Log1p / Poisson-GLM / NegBin-GLM / ZIP-EM）

- **项目编号**：`count-reg-ols-poisson-nb-zip-lab--gem31f8--p13`（Batch `20261230-gem-31f8` / `P13`）
- **类别**：`E` — 探索性科学研究与多基线对照实验
- **状态**：`已完成 (V3)` | **入口**：`experiment.py`
- **独立评审**：3 名只读独立子智能体评审
- **官方实验结论**：`成立`

## 简介
跨 12 固定种子在等离散 Poisson 与过离散 NegBin (alpha=1.5) 双场景下对比 OLS-Log1p、Poisson-GLM、NegBin-GLM 与 ZIP-EM。V3 采用严格预测负对数似然（Predictive NLL）评估：在过离散场景中 NegBin-GLM (2.0309) 以 12/12 胜率显著优于 Poisson-GLM (3.2063, t=-9.507) 与 ZIP-EM (2.7509, t=-7.87)，且在等离散场景与 Poisson 持平 (1.7692 vs 1.7677)，官方结论「成立」。

## 真实验证记录
- `12 seeds 3101..3112; Overdispersed NB NLL=2.0309 vs Poi=3.2063 (t=-9.507, 12/12) & ZIP=2.7509 (t=-7.87, 12/12); Verdict=成立`

## V0–V3 迭代日志
- V0: 设计等离散与过离散计数回归对照方案与 12 固定种子。
- V1: 实现 IRLS 计数回归原型并完成初版基准。
- V2: 3 名独立评审员一致判定 NEEDS_FIX：指出初版仅用 Poisson Deviance 评分且未显著（t=-0.56）、缺失严格 NB2 NLL 及 ZIP 模型。
- V3: 全面重构引入 EM 算法 ZIP-EM 模型、精确 NB2/Poisson/ZIP 预测 NLL、离散参数 alpha 估计报告与配对 t 检验，12/12 显著通过并复检更新图表。

## 权威参照
- P. McCullagh & J. A. Nelder, Generalized Linear Models, 2nd ed., Chapman & Hall (1989)
- A. C. Cameron & P. K. Trivedi, Regression Analysis of Count Data, 2nd ed., Cambridge University Press (2013)
- D. Lambert, Zero-Inflated Poisson Regression, with an Application to Defects in Manufacturing, Technometrics (1992)
