# 迭代记录（V0–V3） · rasterforge-3d-cpu--g1a4--p15

- **V0（立项与参照研究）**：完成 3 个真实优秀开源参照分析与差距对照，登记槽位 `P15`。
- **V1（核心可运行原型与首轮自测）**：完成端到端核心实现、自动化测试与首批实测证据。
- **V2（独立评审整改与复验）**：V2 fixes: (1) Eliminated dual-axis UV seam wrap-around stripes in `make_torus` via `(nu+1)*(nv+1)` seam-duplicated vertices (re-rendered & visually verified clean via `view_file`!); (2) Added near-plane `w <= 0.1` triangle cull guard.
- **V3（收口打磨与证据齐备）**：全部自动化测试通过，补齐审计文档、目录元数据与复现命令。
