# 迭代记录（V0–V3） · adaptive-mesh-heat-fdm--g1a4--p04

- **V0（立项与参照研究）**：完成 3 个真实优秀开源参照分析与差距对照，登记槽位 `P04`。
- **V1（核心可运行原型与首轮自测）**：完成端到端核心实现、自动化测试与首批实测证据。
- **V2（独立评审整改与复验）**：V2 fixes: (1) Replaced acausal T_end exponential ramp with causal space-time linear interpolation of coarse time history uc(t); (2) Added gradient threshold sweep {0.15, 0.25, 0.35, 0.45}; (3) Added sharp-hotspot (sigma=0.020) counterexample proving Causal AMR (18.4% DoFs, 0.12% PeakErr, 0.048s) Pareto-dominates uniform_49 (24.3% DoFs, 2.58% err) and uniform_65 (43.8% DoFs, 1.01% err); (4) Fixed L-shape exterior plot mask.
- **V3（收口打磨与证据齐备）**：全部自动化测试通过，补齐审计文档、目录元数据与复现命令。
