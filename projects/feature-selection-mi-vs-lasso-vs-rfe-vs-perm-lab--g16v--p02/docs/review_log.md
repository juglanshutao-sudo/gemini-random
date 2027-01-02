# Review & Remediation Log — P02 (feature-selection-mi-vs-lasso-vs-rfe-vs-perm-lab--g16v--p02)

- **Batch**: `20261230-g16v`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复 P0 视觉截断缺陷：动态放开 Panel B 负 R² 下限并加入 y=0 基线，Panel C 改为对数耗时轴清晰呈现各方法 IQR 误差棒。
- 将 Lasso 升级为内层 3 折 CV 自适应 λ 与标准化，RFE 改为标准 step=1，互信息加入 Miller-Madow 有限样本偏差修正，并增补 Linear Ridge + RBF KRR 双家族下游评估器。
- 修复 select_permutation_krr 在小样本 n<=40 的空训练集切片缺陷及 select_rfe_ridge 的 k 边界校验，经 view_file 实图复验。

## Post-Remediation Verification

单线程 12 种子（n=260, d=40, k=5）实测：Linear Sparse 与 Low-SNR Noisy 下 CV-Lasso、Step-1 RFE 与 Perm Imp 均取得完美支持集恢复 F1=1.00（测试 R²=0.940 / 0.710）；Collinear (ρ=0.94) 下 CV-Lasso 保持 F1=1.00（R²=0.941）领先 Step-1 RFE（0.80）与边际置换 Perm Imp（0.60，受共线稀释）；Nonlinear (XOR/sin) 下 Perm Imp (KRR) 取得最高 F1=0.70（KRR R²=0.609），显著超越 Mutual Info（F1=0.60, R²=0.380）与线性方法 CV-Lasso/RFE（F1=0.40, R²=0.101）；耗时上 Step-1 RFE（1.47–1.67 ms）最快，CV-Lasso 共线场景达 40.12 ms。
