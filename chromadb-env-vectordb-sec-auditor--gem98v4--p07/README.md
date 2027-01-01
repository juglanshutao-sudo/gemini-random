# ChromaDB (.env) 向量数据库离线安全审计器

- **项目编号**：`chromadb-env-vectordb-sec-auditor--gem98v4--p07`（批次 `20270101-gem-98v4` / 槽位 `P07`）
- **类别**：`C` — 真实生态配置与协议离线安全审计工具
- **入口文件**：`chromadb_auditor.py`
- **独立评审人数**：1 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）
- **真实需求证据**：真实需求证据：RAG 应用自托管 ChromaDB 时默认关闭鉴权且绑定 0.0.0.0 并开启遥测，大量公网实例暴露私有知识库向量与元数据。

## 简介与核心结果

面向 ChromaDB 向量数据库服务 .env 配置的离线安全审计器，覆盖 CHR-001~CHR-008（公网监听缺认证提供方、弱/明文内联 Token 凭据、CORS 通配符允许任意跨域检索、默认遥测未关闭、开放重置端点与缺失持久卷/限流保护）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 1 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：响应独立评审 #1（Reviewer B）：_strip_comment 补齐双引号转义状态追踪；host.strip('[]') 正确识别 [::1] 回环地址；CSV 格式 CORS 列表逐项剥离首尾引号后再检测 '*'；自测与回归全通过（高危 0 分/8 项，加固 100 分/0 项）。

## 真实权威参照

- [ChromaDB Official Documentation: Deployment & Authentication](https://docs.trychroma.com/deployment/auth)
- [ChromaDB Official Documentation: Environment Variables & Telemetry](https://docs.trychroma.com/telemetry)
- [OWASP Top 10 for LLM Applications — Vector & Embedding Weaknesses](https://genai.owasp.org/llmrisk/llm08-vector-and-embedding-weaknesses/)
