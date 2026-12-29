# 迭代记录（V0–V3） · srt-shift-qc-studio--g1a4--p06

- **V0（立项与参照研究）**：完成 3 个真实优秀开源参照分析与差距对照，登记槽位 `P06`。
- **V1（核心可运行原型与首轮自测）**：完成端到端核心实现、自动化测试与首批实测证据。
- **V2（独立评审整改与复验）**：V2 fixes: (1) Wired `--anchor1` / `--anchor2` two-point linear resync flags into CLI `main()`; (2) Dropped fully-negative shifted cues instead of emitting 1ms ghost cues; (3) Added hourless WebVTT `MM:SS.mmm` timestamp support.
- **V3（收口打磨与证据齐备）**：全部自动化测试通过，补齐审计文档、目录元数据与复现命令。
