# Milvus milvus.yaml 向量数据库静态安全审计器

- **项目 ID**：`milvus-yaml-vectordb-sec-auditor--gem37f4--p10`
- **所属批次**：`20261231-gem-37f4`（槽位 `P10`，类别 `C` — 真实运维安全审计与协议调试工具）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`audit_milvus.py`
- **独立评审**：1 名独立只读评审员

## 项目简介
审计 RAG/AI 基础设施核心组件 Milvus 的 milvus.yaml 配置，覆盖鉴权开关、服务端 TLS 模式、MinIO/etcd 传输加密及全部重复键实例的硬编码凭据检查（防同名键遮蔽绕过）。

## 真实需求证据
随着企业级 RAG 与向量检索规模化部署，默认关闭 authorizationEnabled 与 MinIO/etcd TLS 的 Milvus 集群已成为 AI 数据泄露的新兴高危面。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审指出引号内 # 被误截断且小写环境变量 ${milvus_root_pw} 误报；V3 升级引号感知注释剥离并放宽环境变量正则至大小写字母，保留全部重复键遍历审计，自测通过（insecure=7, hardened=0）。

## 权威参照
- [Milvus Docs — Enable RBAC & Authentication](https://milvus.io/docs/authenticate.md)
- [Milvus Docs — Configure TLS Encryption](https://milvus.io/docs/tls.md)
- [OWASP Top 10 for LLM Applications — Sensitive Information Disclosure](https://owasp.org/www-project-top-10-for-large-language-model-applications/)
