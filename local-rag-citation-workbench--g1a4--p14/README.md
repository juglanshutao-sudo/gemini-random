# P14 · Local RAG Citation Workbench (`local-rag-citation-workbench--g1a4--p14`)

> 批次 `20261230-g1a4` · 类别：**E AI工作流应用** · 当前阶段：**V1**

## 核心能力与参照
- 参照 [local-rag-mcp](https://github.com/Gilligan-Tech-Inc/local-rag-mcp)、[groundrails](https://github.com/stellarshenson/groundrails) 与 [Agentic-RAG](https://github.com/WissamKahwaji/Agentic-RAG)。
- 零云端 SQLite FTS5 BM25（安全转义 C++/引号并归一化负值）+ TF-IDF 余弦混合检索，按标题切块保留精确字符偏移，输出 `GROUNDED` / `CONTRADICTION`（数值矛盾）/ `UNSUPPORTED` 三态审计结果并导出 Markdown 证据包。
