# 独立评审记录 · lsh-vs-hnsw-recall-lab--g1a4--p03

- **独立评审人数**：3 名（真实独立子智能体对抗审查，非主线程自评）
- **评审角色**：Exploration Problem & Literature / Method & Implementation / Reproduction & Counterexample Reviewers
- **V2 实质修复与复验**：V2 fixes: (1) Implemented authentic hnswlib Algorithm 4 diversity heuristic (SELECT-NEIGHBORS-HEURISTIC) with deduplicated adjacency; (2) Fixed entry-point NFE double-counting; (3) Removed fake np.arange(k) LSH empty-bucket fallback and reported empty_bucket_rate; (4) Added multi-config LSH & PQ Pareto sweeps at N=2000 + Multi-Island ablation proving Alg. 4 boosts Recall@10 from 0.577 to 0.996 (+41.9pp).
- **最终验收状态**：在声明范围内获得支持（N=2000 完整 2x2 帕累托前沿与多岛图连通消融均获验证）
