# Apache APISIX (config.yaml) API 网关安全配置审计器

- **项目 ID**：`apisix-yaml-gateway-sec-auditor--gem94r9--p06`
- **批次**：`20270101-gem-94r9`（槽位 `P06` / 分类 `C - 安全配置审计与协议离线安全调试器`）
- **入口文件**：`audit_apisix.py`
- **独立评审数**：1 名
- **真实需求证据**：Apache APISIX 默认 admin_key 与开放 Admin API 曾引发高危漏洞（如 CVE-2020-13945），平台安全团队在部署网关前需对 config.yaml 进行离线基线扫描。

## 项目简介

离线扫描 Apache APISIX config.yaml 的 11 项高危配置（缺失/默认 admin_key、未强制鉴权、allow_admin 宽泛 CIDR≤/8、Admin 明文 HTTP、CORS 放宽、开发模式、弱 TLS 协议、明文 etcd、Control API 暴露与 Server 头泄露），内置 --self-test 全量通过。

## V3 评审修复与复验记录

响应 Reviewer-B 评审修复：将弱 TLS 检测改为按词元集合匹配（修复 TLSv1 尾空格漏检）、补齐缺失 admin_key 告警、etcd HTTP 大小写无关检测及 ipaddress 宽泛 CIDR（prefixlen<=8）识别，边缘测试与自测全通过。

## 权威参照

- [Apache APISIX Documentation: Security Best Practices](https://apisix.apache.org/docs/apisix/security/)
- [NVD CVE-2020-13945: Apache APISIX Default Admin API Key](https://nvd.nist.gov/vuln/detail/CVE-2020-13945)
- [MITRE CWE-798: Use of Hard-coded Credentials](https://cwe.mitre.org/data/definitions/798.html)
