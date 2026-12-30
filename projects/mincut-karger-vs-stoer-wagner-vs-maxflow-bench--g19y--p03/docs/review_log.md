# Review & Remediation Log — P03 (mincut-karger-vs-stoer-wagner-vs-maxflow-bench--g19y--p03)

- **Batch**: `20261230-g19y`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 移除 V1 Karger-Stein 基例中的 Stoer-Wagner 捷径，改为纯随机收缩（k≤6 基例 + t=min(k-1, ceil(1+k/√2)) 防死循环）。
- 实现 O(V²) 边权向量收缩并补齐不连通图零割返回、负权/小数权边界校验。
- 补齐困难桥接图 95% Wilson 置信区间与底部共享图例，经 view_file 实图复验。

## Post-Remediation Verification

单线程 N=64 实测：稀疏桥接图下 Stoer-Wagner（10.86 ms, α=2.66±0.17）与 SciPy Repeated MaxFlow（10.93 ms, α=1.00±0.06）几乎持平，Karger 10 trials 为 12.13 ms（α=1.27±0.07），而纯随机 Karger-Stein 2 trials 因递归分支常数高达 607.71 ms（α=2.63±0.47）；稠密桥接图趋势一致（Stoer-Wagner 11.00 ms vs MaxFlow 12.14 ms vs Karger 11.92 ms vs Karger-Stein 605.65 ms）。但在 N=28 困难桥接图（40 次重复）上，Karger 的精确恢复率随试验数 T=1/2/5/10/20 从 20.0% 缓升至 35.0%/57.5%/80.0%/97.5%，而纯随机 Karger-Stein 从 T=1 起即保持 100.0%（95% Wilson CI [91.2%, 100%]）。
