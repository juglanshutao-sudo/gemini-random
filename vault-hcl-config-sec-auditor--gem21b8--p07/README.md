# HashiCorp Vault HCL 配置文件离线安全基线审计工具

- **项目 ID**：`vault-hcl-config-sec-auditor--gem21b8--p07`
- **所属批次**：`20261230-gem-21b8`（槽位 `P07`）
- **分类**：C — 安全审计与配置治理
- **定位与评审**：含真实需求证据（1 名独立评审）
- **入口文件**：`vault_sec_audit.py`

## 项目简介

离线审计 HashiCorp Vault server.hcl 的密钥管理安全基线 CLI，覆盖 tls_disable、明文 mlock 关闭、公网监听地址、UI 暴露、TLS 最低版本与证书/私钥缺失（VLT-007）及缺失 listener 块（VLT-008）。

## 真实需求证据

HashiCorp Vault 集中保管企业级密钥与根凭证，生产加固中禁用 TLS、关闭 disable_mlock 或遗漏证书路径将直接破坏密钥机密性，离线 HCL 审计可在部署前拦截高危配置回退。

## 运行与验证

运行 `python3 vault_sec_audit.py --self-test` 或 `python3 vault_sec_audit.py vault.hcl`。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2 发现 2 个 MAJOR 缺陷：启用 TLS 时未核验 listener 块内是否实际声明 tls_cert_file 与 tls_key_file；以及空配置或完全缺失 listener 块时静默返回 0 告警。
- **V3**：新增 VLT-007（逐 listener 校验 tls_cert_file/tls_key_file 完整性）与 VLT-008（检测缺失 listener 块），扩展边界自测全量 PASS（bad=6, good=0, edge_cases=PASS）。

## 权威参照

- [HashiCorp Vault Docs — Production Hardening Guide](https://developer.hashicorp.com/vault/tutorials/operations/production-hardening)
- [HashiCorp Vault Docs — TCP Listener Configuration](https://developer.hashicorp.com/vault/docs/configuration/listener/tcp)
- [CIS Benchmarks — Secrets Management & TLS Hardening](https://www.cisecurity.org/cis-benchmarks)
