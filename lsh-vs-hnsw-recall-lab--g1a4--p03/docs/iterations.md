# 迭代记录（V0–V3） · lsh-vs-hnsw-recall-lab--g1a4--p03

- **V0（立项与参照研究）**：完成 3 个真实优秀开源参照分析与差距对照，登记槽位 `P03`。
- **V1（核心可运行原型与首轮自测）**：完成端到端核心实现、自动化测试与首批实测证据。
- **V2（独立评审整改与复验）**：V2 fixes: (1) Implemented authentic hnswlib Algorithm 4 diversity heuristic (SELECT-NEIGHBORS-HEURISTIC) with deduplicated adjacency; (2) Fixed entry-point NFE double-counting; (3) Removed fake np.arange(k) LSH empty-bucket fallback and reported empty_bucket_rate; (4) Added multi-config LSH & PQ Pareto sweeps at N=2000 + Multi-Island ablation proving Alg. 4 boosts Recall@10 from 0.577 to 0.996 (+41.9pp).
- **V3（收口打磨与证据齐备）**：全部自动化测试通过，补齐审计文档、目录元数据与复现命令。
