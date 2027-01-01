# PostgREST (postgrest.conf) REST API 离线安全配置审计器

- **批次编号**：`20270102-gem-102z8`（`P05` / `gem102z8`）
- **项目目录**：`postgrest-conf-api-sec-auditor--gem102z8--p05`
- **分类**：`C` — 真实需求安全审计与工程工具
- **入口文件**：`audit_postgrest.py`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

纯 Python 标准库离线安全审计器，静态解析 postgrest.conf，检测 12 类高危风险（含 JWK JSON 结构校验、PostgreSQL URI 协议与多重 sslmode 参数核查、CORS 逗号切分通配符检测、特权匿名角色、OpenAPI 暴露与服务端绑定风险）并输出 0–100 安全评分与修复建议。

## 真实需求证据

真实生产运维痛点：PostgREST 直接将 PostgreSQL Schema 暴露为 REST API，配置中的弱 jwt-secret（<32 字节或未用 JWK）、高权限 db-anon-role（如 postgres/superuser）、明文 db-uri 凭证、sslmode=disable/allow、通配符 CORS 或过高 max-rows 均会直接导致数据库越权与数据泄露。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：根据独立评审（Reviewer-B）修复四项边界逻辑：以 json.loads() 校验 { 开头 jwt-secret 是否含合法 kty/keys；检查 URI 中所有/末位 sslmode 参数；校验 postgres/postgresql 协议头；按逗号切分 CORS 头精准识别通配符 *。复验自测 PASS（insecure_findings=12, hardened_score=100, edge_findings=5）。

## 运行与复验方式

```bash
python3 audit_postgrest.py --self-test
```

## 权威参照（References）

- [PostgREST Official Documentation — Configuration Reference](https://docs.postgrest.org/en/stable/references/configuration.html)
- [PostgREST Official Documentation — Security & Roles](https://docs.postgrest.org/en/stable/explanations/db_authz.html)
- [OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/)
