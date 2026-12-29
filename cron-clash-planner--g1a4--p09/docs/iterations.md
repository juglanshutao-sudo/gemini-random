# 迭代记录（V0–V3） · cron-clash-planner--g1a4--p09

- **V0（立项与参照研究）**：完成 3 个真实优秀开源参照分析与差距对照，登记槽位 `P09`。
- **V1（核心可运行原型与首轮自测）**：完成端到端核心实现、自动化测试与首批实测证据。
- **V2（独立评审整改与复验）**：V2 fixes: (1) Fixed minimal-shift optimizer to score candidate minutes across ALL actual firing hours (not `00:m`); (2) Supported `dow=7->0` and `n/step` ranges; (3) Scoped `FALL_BACK_DUPLICATE` strictly to jobs firing in repeated minutes and removed `[:20]` truncation.
- **V3（收口打磨与证据齐备）**：全部自动化测试通过，补齐审计文档、目录元数据与复现命令。
