# Matrix Synapse homeserver.yaml 离线安全配置审计器

- **项目 ID**: `matrix-synapse-homeserver-yaml-sec-auditor--gem114m1--p05`
- **所属批次**: `20270102-gem-114m1`（槽位 `P05`）
- **分类**: C. 安全配置审计与协议调试工具
- **当前状态**: 已完成（`V3`，独立评审 1 份）

## 简介与核心验证

针对自托管 Matrix Synapse 联邦通信服务器的 homeserver.yaml 离线静态安全审计 CLI，覆盖无验证开放注册、弱密钥、非 HTTPS public_baseurl、URL 预览 SSRF 私有网段黑名单缺失、非 TLS 公网监听及远程 PostgreSQL 缺少 sslmode 等 8 类高危配置。

## 真实需求证据

真实自托管运维痛点：Matrix Synapse 社区与 Element 官方安全公告长期记录因 enable_registration_without_verification、缺失 url_preview_ip_range_blacklist 及公网无 TLS 监听引发的垃圾账号泛滥与内网 SSRF 风险。

## 运行与验证

```bash
python3 audit_synapse.py --self-test
```

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 1 名独立只读子智能体评审。
- **V3**: 依据独立评审 #2 意见，升级降级 YAML 解析器为引号感知注释剥离、收紧 SYN-004 强制 HTTPS（仅豁免回环）、SYN-005 核验关键私网 CIDR 集合、SYN-006 覆盖缺失 bind_addresses 默认公网监听，并为 CLI 添加异常退出码 2 与高危退出码 1，自测 8/8 规则全通过。

## 权威参照

- [Matrix Synapse Official Configuration Manual (homeserver.yaml)](https://element-hq.github.io/synapse/latest/usage/configuration/config_documentation.html)
- [Matrix Synapse URL Preview SSRF Security Documentation](https://element-hq.github.io/synapse/latest/usage/configuration/config_documentation.html#url_preview_ip_range_blacklist)
- [OWASP Server-Side Request Forgery (SSRF) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
