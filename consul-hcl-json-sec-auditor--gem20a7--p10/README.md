# HashiCorp Consul HCL/JSON 配置安全基线离线审计器

- **项目编号**：`consul-hcl-json-sec-auditor--gem20a7--p10`（Batch `20261230-gem-20a7` / `P10`）
- **类别**：`C` — 安全审计与配置治理
- **入口文件**：`consul_sec_audit.py`
- **当前状态**：`已完成`（`V3`）

## 简介

同时支持 HCL 与 JSON 格式的 HashiCorp Consul 离线安全审计器，覆盖 ACL 零信任默认拒绝、Gossip 加密密钥、mTLS 双向验证、client_addr 多地址通配检测及远程/本地脚本检查 RCE 风险告警。

## 真实需求证据

HashiCorp Consul 默认不启用 ACL 拒绝策略且若开启 enable_script_checks 结合公网 client_addr 暴露可直接导致远程代码执行（RCE），离线同时支持 HCL 与 JSON 配置审计是服务网格上线前关键防线。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #2 发现 1 个 CRITICAL 与 2 个 MAJOR 缺陷：工具名含 HCL 但仅调用 json.loads 导致合法 HCL 崩溃、'tls': null 导致 AttributeError、空格分隔多地址 client_addr 漏报，并建议覆盖 enable_local_script_checks。
- **V3**：实现轻量级嵌套块 HCL 解析器（支持 # 与 // 注释、acl/tls.defaults 嵌套块与标量类型），修复 tls:null 防御、多地址拆分检测、新增 enable_local_script_checks 告警与 CI 退出码，JSON+HCL 双格式 --self-test 全量 PASS。

## 参考资料

- [HashiCorp Consul Docs — Security Model & Threat Model](https://developer.hashicorp.com/consul/docs/security)
- [HashiCorp Consul Docs — Access Control List (ACL) System](https://developer.hashicorp.com/consul/docs/security/acl)
- [HashiCorp Consul Docs — Secure Gossip Communication with Encryption](https://developer.hashicorp.com/consul/docs/security/encryption)
