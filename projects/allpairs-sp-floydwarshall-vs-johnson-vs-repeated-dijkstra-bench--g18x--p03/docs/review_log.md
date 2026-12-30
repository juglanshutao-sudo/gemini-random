# Review & Remediation Log — P03 (allpairs-sp-floydwarshall-vs-johnson-vs-repeated-dijkstra-bench--g18x--p03)

- **Batch**: `20261230-g18x`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 补齐 SciPy csgraph C 级对照与 95% t-CI 幂律拟合，验证理论 O(V³) 与 O(V² log V + VE) 斜率差异。
- 在含负权图工况显式禁用 Repeated Dijkstra 并在图表左下角清晰注明原因。
- 三联图完成 view_file 实图复验，曲线、置信带与标注清晰可读。

## Post-Remediation Verification

单线程 5 种子（N=120）实测：sparse_pos 下 SciPy csgraph (J)（1.85 ms, α=1.671±0.329）< Repeated Dijkstra（4.47 ms, α=2.000±0.064）< Johnson（5.28 ms, α=1.967±0.035）≪ Floyd-Warshall（26.79 ms, α=2.742±0.258）；dense_pos 下差距显著收窄但 Floyd-Warshall（58.95 ms, α=2.946±0.012, R²=1.0）仍慢于 Repeated Dijkstra（29.50 ms）与 Johnson（32.22 ms）；sparse_neg_general 下 Johnson（7.28 ms, α=1.969）领先 Floyd-Warshall（34.47 ms, α=2.786）约 4.7×。
