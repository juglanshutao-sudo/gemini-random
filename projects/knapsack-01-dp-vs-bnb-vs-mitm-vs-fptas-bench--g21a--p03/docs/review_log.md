# Review & Remediation Log — P03 (knapsack-01-dp-vs-bnb-vs-mitm-vs-fptas-bench--g21a--p03)

- **Batch**: `20261230-g21a`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 修复 FPTAS 过滤不可行物品后再算 v_max 与单物品兜底，删除废弃的首轮 DP 循环。
- MITM 改用线性双指针归并并保留 Pareto 最优前沿；BnB 强制校验 ok 标志与 w==0 防护。
- Panel B 改用分组对数点图，Panel C 改为 ε-扫描帕累托双轴图并经 view_file 实图复验。

## Post-Remediation Verification

n=30 无相关（W_max=1000, 10 种子）单线程耗时：Branch & Bound 0.054 ms、线性归并 MITM 0.209 ms（较 V1 重复排序大幅提速）、FPTAS (ε=0.1) 6.153 ms、Exact DP 8.047 ms。n=22 Pisinger 四域（W_max=500, 12 种子）下 BnB 在强相关上耗时增至 0.288 ms（无相关 0.031 ms），MITM 在子集和上达 1.138 ms。强相关 n=24 FPTAS ε-扫描（12 种子）：ε=0.05→0.50 时中位耗时由 6.407 ms 降至 0.666 ms，中位间隙由 0.00% 升至 0.078%。
