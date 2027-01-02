# Review & Remediation Log — P03 (scc-tarjan-vs-kosaraju-vs-pathbased-graph-bench--g15u--p03)

- **Batch**: `20261230-g15u`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 将规模档位从 4 档（df=2）扩展至 6 档（V=400..12800, df=4），并将单一大环拓扑改造为真实深链 4 节点 SCC 缩点 DAG。
- 图生成阶段去重并行边并剔除自环，单测新增 Floyd-Warshall 可达性预言机（25 组随机图）及空图/单点/自环/纯 DAG/完全图退化测试。
- 图表统一三面板对数 Y 轴刻度，显式标注阴影带为 IQR，并将 Gabow 改为虚线与 Tarjan 清晰区分，经 view_file 实图复验。

## Post-Remediation Verification

单线程纯求解（V=400..12800, 6 档规模 df=4, 5 种子 × 5 重复）实测：全部 3 类拓扑上三算法划分 100% 一致；V=12800 时单趟栈算法 Tarjan（ER 11.33ms / DAG-Cliques 10.45ms / Deep-Chain 7.34ms）与 Gabow（11.33ms / 10.56ms / 7.41ms）稳定领先需建反向图的两趟 Kosaraju（14.64ms / 13.46ms / 9.62ms）约 1.29–1.31x；幂律拟合斜率 α 位于 1.04–1.16（R^2=0.997–0.999），反映 Python 大图缓存失效带来的微弱超线性常数项。
