# Temperature Scaling vs Platt Scaling vs Isotonic PAV 12 种子概率校准对照实验

- **项目编号**：`platt-vs-temperature-isotonic-uncal-lab--gem98v4--p13`（批次 `20270101-gem-98v4` / 槽位 `P13`）
- **类别**：`D` — 探索性系统算法与鲁棒统计 12 种子对照实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）
- **官方实验结论**：`有条件成立`

## 简介与核心结果

12 种子配对 t 检验（df=11, t_crit=2.201）：对称过自信小校准集（n_cal=180）下 Temperature Scaling ECE=0.0308/NLL=0.5182 显著优于未校准（ECE=0.1273, t=28.06）与 Isotonic PAV（NLL=0.6024, t=6.86）；而在偏移非对称分布（n_cal=500）下 Platt Scaling（ECE=0.0350, NLL=0.5190）显著击败单参数 Temperature Scaling（ECE=0.0987, t=13.97; NLL=0.5448, t=18.23）。官方结论：有条件成立。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 3 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：响应 3 名独立评审（Reviewer A/B/C）：在 results.json 中显式写入 methodological_notes，说明两工况校准集规模差异（n_cal=180 vs 500）及 Isotonic 分段线性插值细节；保持诚实官方结论「有条件成立」并完成复跑校验。

## 基准对比图

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [C. Guo, G. Pleiss, Y. Sun & K. Q. Weinberger (2017), On Calibration of Modern Neural Networks, ICML](https://proceedings.mlr.press/v70/guo17a.html)
- [J. C. Platt (1999), Probabilistic Outputs for Support Vector Machines and Comparisons to Regularized Likelihood Methods](https://www.researchgate.net/publication/2594015_Probabilistic_Outputs_for_Support_Vector_Machines_and_Comparisons_to_Regularized_Likelihood_Methods)
- [B. Zadrozny & C. Elkan (2002), Transforming Classifier Scores into Accurate Multiclass Probability Estimates (Isotonic/PAV), KDD](https://doi.org/10.1145/775047.775151)
