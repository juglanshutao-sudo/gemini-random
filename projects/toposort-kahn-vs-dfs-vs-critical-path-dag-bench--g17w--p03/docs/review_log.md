# Review & Remediation Log — P03 (toposort-kahn-vs-dfs-vs-critical-path-dag-bench--g17w--p03)

- **Batch**: `20261230-g17w`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 将 PERT 计时从含 Kahn 排序拆分为纯正反向松弛度计算（PERT Passes Only），消除 V1 双倍计时偏差。
- 修复负顶点下标静默绕回（Python 负索引）缺陷，改用相对容差判定关键路径零松弛节点。
- 三联图统一共享对数 Y 轴、加入 O(V+E) 参考虚线并将 ±SE 升级为自由度 df=4 的 95% t-置信区间，经 view_file 实图复验。

## Post-Remediation Verification

单线程 6 种子实测（最大规模 V=16000）：三类 DAG 下 Kahn（3.95–8.25 ms, α=1.00–1.07）全程领先 Iterative 3-Color DFS（4.89–9.61 ms, α=1.02–1.04）约 15–20%，并比标准库 graphlib（26.46–38.05 ms, α=1.01–1.04）快 4.6–6.7×；解耦后的 PERT Passes Only（5.15–10.05 ms, α=1.05–1.15）与 Kahn 处于同一量级，全部算法 R² ≥ 0.995 严格符合 O(V+E) 线性扩展。
