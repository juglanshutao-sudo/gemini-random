# 迭代记录（V0–V3） · tinyscheme-bytecode-vm--g1a4--p16

- **V0（立项与参照研究）**：完成 3 个真实优秀开源参照分析与差距对照，登记槽位 `P16`。
- **V1（核心可运行原型与首轮自测）**：完成端到端核心实现、自动化测试与首批实测证据。
- **V2（独立评审整改与复验）**：V2 fixes: (1) Replaced fixed 2000-object GC trigger with adaptive `max(2000, len(alive)*2)` threshold preventing O(N^2) thrashing; (2) Added strict function arity check (`TypeError`); (3) Added unclosed-paren / EOF `SyntaxError` guards in `parse_expr`.
- **V3（收口打磨与证据齐备）**：全部自动化测试通过，补齐审计文档、目录元数据与复现命令。
