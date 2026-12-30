# 右删失生存分析（Kaplan-Meier / Exp-MLE / Weibull-AFT / Cox-PH）12 种子实证研究

- **项目 ID**：`survival-km-exp-weibull-cox-lab--gem29d6--p15`
- **所属批次**：`20261230-gem-29d6`（槽位 `P15`）
- **类别**：`E` — 探索性多基线 12 种子科学实验研究
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

探索性 12 种子（2901–2912）右删失生存分析基准，在 Weibull 递增比例风险与无协变量双峰混合非参数失配两类机制下，对比 Kaplan-Meier、指数回归 MLE、Weibull-AFT MLE 与 Cox 比例风险（Newton-Raphson + Breslow）的 C-index 与综合 Brier 分数。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **复现图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 3 名独立只读评审员代码与方法学审计。
- **V3**：3 名独立评审 PASS/MINOR（确认 Weibull 梯度与 Cox 偏似然 Hessian 精确）。Weibull PH 上 Cox_PH (0.7936) 与 Weibull_AFT (0.7937) C-index 远超 KM (0.500)（H1 成立），且 Weibull Brier 0.1255 优于 Exp_MLE 0.1391（H2 成立）；双峰混合失配下 Weibull 0.2262 劣于非参数 KM 0.2104（H3 否证），诚实结论：部分成立。

## 快速运行与复现

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## 权威参照（≥ 3 个）

- [Cox, D. R. (1972). Regression Models and Life-Tables. JRSS Series B, 34(2), 187-220.](https://doi.org/10.1111/j.2517-6161.1972.tb00899.x)
- [Kaplan, E. L. & Meier, P. (1958). Nonparametric Estimation from Incomplete Observations. JASA, 53(282).](https://doi.org/10.1080/01621459.1958.10501452)
- [Kleinbaum, D. G. & Klein, M. (2012). Survival Analysis: A Self-Learning Text (3rd ed.). Springer.](https://doi.org/10.1007/978-1-4419-6646-9)
