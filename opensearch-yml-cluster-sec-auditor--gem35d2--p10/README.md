# OpenSearch (opensearch.yml) 集群安全配置审计器

- **项目编号**：`opensearch-yml-cluster-sec-auditor--gem35d2--p10`
- **批次与槽位**：`20261231-gem-35d2` / `P10`（类别 C：真实需求安全配置审计与协议调试工具）
- **入口文件**：`opensearch_auditor.py`
- **独立评审份数**：1
## 摘要

支持扁平与缩进嵌套 YAML 语法的 OpenSearch 集群安全审计器，覆盖安全插件禁用、HTTP TLS 关闭、传输层主机名校验关闭、演示证书、默认安全索引初始化、CORS 通配符与无 TLS 公网暴露。

## 真实需求证据

OpenSearch 官方安全部署指南明确要求禁用 demo certificates 与默认安全索引初始化，并强制开启 HTTP/Transport TLS 与主机名校验。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #2 检出 1 个 MAJOR（缩进嵌套 YAML 键无法展平导致漏报 OS-001）与 2 个 MINOR（YAML 1.1 布尔 yes/no/on/off 与正则/列表形式通配符未覆盖）。
- **V3**：实现缩进栈式嵌套 YAML 键展平解析器、支持 YAML 1.1 布尔值与 regex/list CORS/network.host 检查，并通过 V3 --self-test 2/2。

## 权威参照

- [OpenSearch Docs — Security Configuration (opensearch.yml)](https://opensearch.org/docs/latest/security/configuration/yaml/)
- [OpenSearch Docs — Configuring TLS Certificates](https://opensearch.org/docs/latest/security/configuration/tls/)
- [OWASP — Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
