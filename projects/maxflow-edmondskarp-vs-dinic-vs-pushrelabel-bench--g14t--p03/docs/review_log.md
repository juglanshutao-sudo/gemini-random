# Review & Remediation Log — P03 (maxflow-edmondskarp-vs-dinic-vs-pushrelabel-bench--g14t--p03)

- **Batch**: `20261230-g14t`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 将 Dinic 阻塞流 DFS 重构为迭代栈实现（通过 n=1500 长链单测零 RecursionError），移除 10^18 容量上限（通过 10^25 大容量单测），并增加负容量边 ValueError 校验与 Push-Relabel gap() 指针重置。
- 基准计时严格剥离构图开销改为 solve-only 口径，加入预热与 3x 重复取中位数，并利用 scipy.stats.linregress 输出 α ± SE 与 R²。
- 图表加密对数纵轴刻度并使用空心三角区分 Push-Relabel 与 Dinic 重叠曲线，经 view_file 视觉复验清晰可读。

## Post-Remediation Verification

单线程 6 种子 × 3 重复（纯求解耗时, 全部通过 max-flow == min-cut 校验）实测：分层网格图（V=218, E=602）上迭代 Dinic 最快（0.984ms, α=1.33±0.03, R²=1.00），领先 Push-Relabel（3.163ms, α=1.54±0.06）3.2x、领先 Edmonds-Karp（9.461ms, α=1.95±0.02）9.6x；稠密随机图（p=0.45, V=100, E=4460）上 Push-Relabel 扩展指数最优（α=1.82±0.07, 3.334ms）并在 V=100 反超 Dinic（3.436ms, α=2.17±0.15），领先 EK（10.727ms, α=2.64±0.06）3.2x；单位容量二分图（V=442, E=1760）上 Push-Relabel（2.220ms, α=1.16±0.01）与 Dinic（2.285ms, α=1.39±0.03）较 EK（17.369ms, α=1.92±0.02）提速 7.8x。
