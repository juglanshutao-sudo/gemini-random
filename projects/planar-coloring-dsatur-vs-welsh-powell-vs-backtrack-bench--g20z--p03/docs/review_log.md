# Review & Remediation Log — P03 (planar-coloring-dsatur-vs-welsh-powell-vs-backtrack-bench--g20z--p03)

- **Batch**: `20261230-g20z`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 新增 _validate_simple_graph 拒绝自环与不对称边，修复 Smallest-Last 哨兵与 is_valid_coloring 长度校验。
- 在 Exact BnB 中引入贪心最大团下界预着色与节点/耗时遥测，并激活 Crown 对抗图基准与 20 种子 Wilson 95% CI。
- Panel B 标出离散 4 色/5 色频次、Panel C 升级为对数坐标 IQR 带，经 view_file 实图复验清晰可读。

## Post-Remediation Verification

20 种子实测：ER(26, 0.45) 上 Exact BnB 20/20 全解（中位 0.217 ms, 6 节点），DSATUR 精确色数恢复率达 80%（Wilson 95% CI [58.4%, 91.9%]，均值超额 +0.20 色），远胜 Smallest-Last（15%, +1.00 色）与 Welsh-Powell（10%, +1.05 色）；平面 Delaunay(N=48) 上 Smallest-Last（均值 4.60 色，4 色 8/20、5 色 12/20、max 5）与 DSATUR（均值 4.65 色，4 色 7/20、5 色 13/20、max 5）均显著优于 Welsh-Powell（均值 5.00 色，仅 1/20 达 4 色且出现 6 色）；对抗皇冠图（N=24, χ=2）中交替贪心序退化至 12 色，三种启发式均完美恢复 2 色。
