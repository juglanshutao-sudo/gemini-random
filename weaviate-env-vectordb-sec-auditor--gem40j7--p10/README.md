# Weaviate .env / Compose 向量库环境变量安全审计器

- **项目编号**：`weaviate-env-vectordb-sec-auditor--gem40j7--p10`
- **批次 / 槽位**：`20261231-gem-40j7` / `P10`
- **类别**：`C`（安全配置静态审计与协议调试工具）
- **入口文件**：`audit_weaviate.py`
- **独立评审人次**：1

## 项目简介

静态审计 Weaviate 向量数据库 .env 与 Docker Compose 环境变量，检测匿名访问启用、缺失 API Key/OIDC 认证、低熵弱密钥、明文外部模块密钥、DEBUG 日志与遥测上报。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员深度审查。
- **V3**：V2 独立评审 MAJOR：发现未引号值尾部内联 # 注释导致 WV-001/LOG_LEVEL 漏报、空占位符绕过及 WV-006 规则 ID 复用；V3 剥离内联注释、收紧环境变量正则、增加字符熵校验并拆分 WV-008，--self-test 2/2 通过。

## 权威参照

- [Weaviate Docs — Authentication & API Key Security](https://weaviate.io/developers/weaviate/configuration/authentication)
- [Weaviate Docs — Environment Variables Configuration](https://weaviate.io/developers/weaviate/config-refs/env-vars)
- [OWASP Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
