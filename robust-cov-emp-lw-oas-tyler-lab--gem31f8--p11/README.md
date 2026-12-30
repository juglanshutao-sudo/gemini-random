# 高维重尾协方差估计多基线探索实验（Empirical / Ledoit-Wolf / OAS / Reg-Tyler-M）

- **项目编号**：`robust-cov-emp-lw-oas-tyler-lab--gem31f8--p11`（Batch `20261230-gem-31f8` / `P11`）
- **类别**：`E` — 探索性科学研究与多基线对照实验
- **状态**：`已完成 (V3)` | **入口**：`experiment.py`
- **独立评审**：3 名只读独立子智能体评审
- **官方实验结论**：`有条件成立`

## 简介
在 p=25, n=40 条件下跨 12 固定种子（3101..3112）对比 Empirical-MLE、Ledoit-Wolf、OAS 与正则化 Tyler M 估计器。在 Student-t(nu=3)+10% 离群值场景下，Reg-Tyler-M 相对 Frobenius 误差 0.6172 显著优于 Ledoit-Wolf (1.3949, t=-3.14, 12/12 胜) 与 OAS (3.5341, t=-2.855, 12/12 胜)；在纯净高斯场景下略逊于 Ledoit-Wolf (+9.3%)，诚实判定为「有条件成立」。

## 真实验证记录
- `12 seeds 3101..3112; StudentT Reg-Tyler-M=0.6172 vs LW=1.3949 (t=-3.14, 12/12 wins); Verdict=有条件成立`

## V0–V3 迭代日志
- V0: 提出可证伪假设与失败判据，设定 Gaussian-Toeplitz 与 StudentT-Outliers 双场景及 12 固定种子。
- V1: 实现 4 种无外部泄漏的协方差估计器，运行 --self-test 与 12 种子基准并视觉检查图表。
- V2: 3 名独立评审员验证收敛性（<=15 步）与结论诚实性，建议补充配对 t 检验、修正 docstring 并裁剪负向误差棒。
- V3: 补齐配对 t 检验与胜率记录、统一 Reg-Tyler-M 命名与文档、裁剪 0 下界误差棒并复跑复检图表。

## 权威参照
- O. Ledoit & M. Wolf, A Well-Conditioned Estimator for Large-Dimensional Covariance Matrices, JMVA (2004)
- Y. Chen, A. Wiesel, Y. C. Eldar & A. O. Hero, Shrinkage Algorithms for MMSE Covariance Estimation, IEEE TSP (2010)
- Y. Chen, A. Wiesel & A. O. Hero, Robust Shrinkage Estimation of High-Dimensional Covariance Matrices, IEEE TSP (2011)
