# Meilisearch config.toml 搜索引擎安全审计器

- **批次 / 槽位**：`20261231-gem-39h6` / `P07`
- **类别**：C（真实运维安全审计与协议调试工具）
- **入口文件**：`audit_meilisearch.py`
- **独立评审**：1 人次（已完成 V0—V3 闭环）

## 项目摘要

基于标准库 tomllib 静态审计 Meilisearch config.toml，检测 development 模式绕过 master_key、弱/短主密钥（<16 字节）、非回环明文绑定、残缺 TLS 证书配置、DEBUG 日志与超大请求体 DoS 风险。

## 真实需求证据

Meilisearch 在 development 模式下默认无需 master_key 且暴露管理接口，生产环境公网无 TLS 绑定或使用短主密钥会导致索引数据被任意读取与篡改。

## V3 评审修复与复验

V2 独立评审指出 _parse_bytes 缺少 TB/TiB 单位、bool 类型误解析及显式内网 IP 未纳入非回环检测（MINOR）；V3 已全部补齐并通过自测 3/3。

## 权威参照

- [Meilisearch Docs — Configure Meilisearch (config.toml)](https://www.meilisearch.com/docs/learn/configuration/instance_options)
- [Meilisearch Docs — Security & Master Key Best Practices](https://www.meilisearch.com/docs/learn/security/basic_security)
- [OWASP API Security Top 10](https://owasp.org/API-Security/)
