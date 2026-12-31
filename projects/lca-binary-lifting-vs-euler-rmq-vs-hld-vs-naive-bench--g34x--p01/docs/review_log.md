# P01 独立对抗评审与 V0–V3 迭代记录

- **项目**：最近公共祖先 (LCA) 四引擎基准台 (Binary Lifting vs Euler-Tour RMQ vs HLD vs Naive) (`lca-binary-lifting-vs-euler-rmq-vs-hld-vs-naive-bench--g34x--p01`)
- **批次**：`20261231-g34x`
- **评审配置**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **视觉/静态核验**：`passed_real_png_visual_inspection`

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/networkx/networkx
- https://github.com/maxibor/sam2lca
- https://github.com/topics/lowest-common-ancestor?o=asc&s=forks

NetworkX 侧重通用图算法接口而非多结构 LCA 延迟/内存对照；sam2lca 面向生物信息学分类树；开源 LCA 仓库多为单算法模板。本项目在统一单线程基准框架下量化 4 种经典 LCA 索引在极端拓扑下的时空权衡。

## 2. 独立对抗评审发现与 V2 整改闭环
R1 指出 tracemalloc 包裹 build_ms 造成预处理计时失真并要求 GC 隔离与中位数/IQR；R2 发现 generate_tree(1, 'caterpillar') IndexError 边界缺陷；R3 指出 Panel C/D 图例遮挡柱状图。V2 全部修复并通过 2/2 单元测试与真实 PNG 视觉复验。

## 3. V3 最终复验结论
- 单元测试：`PYTHONPATH=. python3 -m unittest discover -s tests` 全部通过。
- 核心结果：N=10,000 Caterpillar 树上 HLD 达 0.198 µs/query（比 Naive 34.221 µs 快 172×，比 Euler-Tour RMQ 0.476 µs 快 2.4× 且内存仅为后者的 1/3.9）；Skewed 树上 Euler-Tour RMQ 达 0.299 µs/query 领先。
- 环境限制说明：无 GitHub PAT 凭据（`completed_local_pending_remote_push`）；沙箱无头 Chromium 不可用（`blocked_by_sandbox_chromium_zygote`），所有探索图表均经真实 PNG 视觉检查。
