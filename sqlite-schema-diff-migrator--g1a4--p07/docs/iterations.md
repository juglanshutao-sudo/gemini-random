# 迭代记录（V0–V3） · sqlite-schema-diff-migrator--g1a4--p07

- **V0（立项与参照研究）**：完成 3 个真实优秀开源参照分析与差距对照，登记槽位 `P07`。
- **V1（核心可运行原型与首轮自测）**：完成端到端核心实现、自动化测试与首批实测证据。
- **V2（独立评审整改与复验）**：V2 fixes: (1) Added `quote_ident()` and regex `CREATE TABLE [IF NOT EXISTS]` header rewriting; (2) Captured and recreated table triggers during 12-step rebuild; (3) Switched `dry_run_verify()` from `shutil.copy2` to WAL-safe `sqlite3.Connection.backup()`.
- **V3（收口打磨与证据齐备）**：全部自动化测试通过，补齐审计文档、目录元数据与复现命令。
