# 保序单调回归多基线探索实验（Linear-OLS / Poly-Deg3 / Isotonic-PAVA / Smoothed-PAVA）

- **项目编号**：`isotonic-monotone-reg-ols-pava-lab--gem31f8--p15`（Batch `20261230-gem-31f8` / `P15`）
- **类别**：`E` — 探索性科学研究与多基线对照实验
- **状态**：`已完成 (V3)` | **入口**：`experiment.py`
- **独立评审**：3 名只读独立子智能体评审
- **官方实验结论**：`成立`

## 简介
跨 12 固定种子在平滑 Sigmoid 单调函数与阶梯跳变单调函数双场景下对比 Linear-OLS、Poly-Deg3、O(n) Isotonic-PAVA 与高斯核平滑 Smoothed-PAVA。在平滑场景 Smoothed-PAVA MSE (0.0118) 较原始 PAVA (0.0293) 降低 60% (t=-6.073, 12/12 胜) 且单调违约率 0.0%（Poly-Deg3 违约率 15.66%）；在阶梯跳变场景原始 PAVA (0.0303) 显著击败 Poly-Deg3 (0.1727, t=-30.907) 与 OLS (0.2056)，官方结论「成立」。

## 真实验证记录
- `12 seeds 3101..3112; Sigmoid Smoothed-PAVA vs PAVA t=-6.073 (12/12, 0% viol); Step PAVA vs PolyDeg3 t=-30.907 (12/12); Verdict=成立`

## V0–V3 迭代日志
- V0: 设定平滑 Sigmoid 与阶梯跳变双单调场景，确立 MSE 与单调违约率双指标。
- V1: 实现精确 O(n) PAVA 与高斯核 TP2 保序平滑，完成 12 种子基准与图表可视化。
- V2: 3 名独立评审员验证 PAVA 精确性与非均匀网格单调性（100 次偏态测试 0 违约），指出文档注释冗余与缺失配对 t 检验。
- V3: 修正 TP2 保序数学注释、补充配对 t 检验并显式记录 Poly-Deg3 的 MSE-单调性权衡。

## 权威参照
- R. E. Barlow et al., Statistical Inference under Order Restrictions, Wiley (1972)
- M. Ayer et al., An Empirical Distribution Function for Sampling with Incomplete Information, Ann. Math. Stat. (1955)
- R. Mukerjee, Monotone Nonparametric Regression, Ann. Statist. 16(2), 741-750 (1988)
