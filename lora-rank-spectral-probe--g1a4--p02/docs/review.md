# 独立评审记录 · lora-rank-spectral-probe--g1a4--p02

- **独立评审人数**：3 名（真实独立子智能体对抗审查，非主线程自评）
- **评审角色**：Exploration Problem & Literature / Method & Implementation / Reproduction & Counterexample Reviewers
- **V2 实质修复与复验**：V2 fixes: (1) Eliminated test-set LR leakage via strict train/val/test split; (2) Enforced exact parameter parity via r_eff=min(r, d_in, d_out) (r=8: 1700 params across all LoRA methods); (3) Fixed authentic rsLoRA scaling (alpha/sqrt(r_eff)); (4) Added PiSSA (Weight-SVD) baseline, 5-seed runs, steps-to-70% convergence metric (29.0 vs 46.0 steps at r=4), and full-rank shift counterexample.
- **最终验收状态**：仅部分获得支持（适应精度与收敛速度获 5 种子无泄漏实证；抗遗忘假设仍被实验反驳）
