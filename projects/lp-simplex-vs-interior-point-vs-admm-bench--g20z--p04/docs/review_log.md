# Review & Remediation Log — P04 (lp-simplex-vs-interior-point-vs-admm-bench--g20z--p04)

- **Batch**: `20261230-g20z`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复三大自研求解器达到 max_iter 仍返回 success=True 的失实问题，并完善两阶段单纯形 Phase I 不可行检测、人工变量退基、真 Bland 离基规则与向量化行消元。
- 将病态基准从行缩放升级为真实 SVD 谱病态 κ=10⁴，种子增至 10 并记录 IQR 带与可行性残差。
- 合并 Panels A/B 图例至底部共享图例并收紧 Panel C 纵轴范围，经 view_file 实图复验彻底消除 V1 图例遮挡。

## Post-Remediation Verification

10 种子单线程实测：40×100 良态 LP 上 Primal-Dual IPM 仅需 1.057 ms（相对目标误差 8.34×10⁻¹⁰, 可行性残差 2.60×10⁻¹¹, 100% 收敛），快于 SciPy HiGHS（6.169 ms）、向量化 Two-Phase Simplex（11.400 ms, 误差 2.07×10⁻¹⁴, 100% 收敛）与 ADMM（26.138 ms, 误差 2.14×10⁻⁴，800 步内未达 1e-5 严格收敛）；在真实 SVD 谱病态 LP（κ=10⁴, 25×60）下，Two-Phase Simplex（误差 6.04×10⁻¹⁴, feas 3.86×10⁻¹⁵, 3.31 ms）与 Primal-Dual IPM（误差 2.53×10⁻⁹, feas 2.89×10⁻¹¹, 0.894 ms）依然稳健，ADMM 目标误差为 3.60×10⁻⁵（feas 3.14×10⁻⁴, 18.63 ms）。
