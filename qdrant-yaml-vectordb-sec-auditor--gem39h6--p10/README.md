# Qdrant config.yaml 向量数据库安全审计器

- **批次 / 槽位**：`20261231-gem-39h6` / `P10`
- **类别**：C（真实运维安全审计与协议调试工具）
- **入口文件**：`audit_qdrant.py`
- **独立评审**：1 人次（已完成 V0—V3 闭环）

## 项目摘要

审计 Qdrant 向量数据库 config.yaml（支持 PyYAML 与零依赖缩进回退解析），检查缺失/弱 api_key、非回环明文暴露、读写密钥未分离、公网 CORS、集群 P2P 未启 TLS、证书残缺与 DEBUG 日志。

## 真实需求证据

RAG 与向量检索生产部署中，未设置 api_key 或未启用 REST/gRPC 与集群 P2P TLS 的 Qdrant 实例会直接暴露企业知识库向量与元数据。

## V3 评审修复与复验

V2 独立评审指出非 dict 节崩溃与显式局域网 IP 未纳入非回环 TLS 检测（MINOR）；V3 已补齐 dict 类型保护与 ipaddress 回环判定，自测 2/2 通过。

## 权威参照

- [Qdrant Docs — Security & Authentication](https://qdrant.tech/documentation/guides/security/)
- [Qdrant Docs — Configuration Reference](https://qdrant.tech/documentation/guides/configuration/)
- [OWASP Top 10 for LLM & Vector Database Security](https://owasp.org/www-project-top-10-for-large-language-model-applications/)
