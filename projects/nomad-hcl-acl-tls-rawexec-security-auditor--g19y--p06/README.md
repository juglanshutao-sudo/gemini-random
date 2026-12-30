# HashiCorp Nomad HCL ACL、mTLS、raw_exec 与通配绑定安全审计器

- **槽位 / 批次**: `P06` / `20261230-g19y`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线审计 HashiCorp Nomad 服务端/客户端 HCL 配置，检测 acl.enabled 关闭、tls.http/rpc/verify_server_hostname/verify_https_client 缺失、client.options 开启高危 driver.raw_exec.enable、bind_addr 通配暴露以及未加密 gossip encrypt 密钥，输出 SARIF 2.1.0。

## 核心机制

实现支持 /* ... */ 块注释与重复同名 HCL 块合并的离线解析器，结合 ipaddress 检测 IPv4/IPv6/IPv4-mapped 通配绑定并拦截 raw_exec 与宽松 ACL 默认策略。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，成功封堵 /* */ 块注释伪装与重复 acl/tls 块覆盖绕过，精准检出 raw_exec 启用、mTLS 缺失与通配 bind_addr，加固配置零误报。

## V2 独立对抗评审整改摘要

- 新增 /* ... */ 块注释剥离与重复 HCL 块合并语义，防止后置覆盖块绕过审计。
- 补齐 verify_server_hostname、verify_https_client 与 gossip encrypt 缺失检查。

## 公开可核验需求证据

- https://discuss.hashicorp.com/t/hcsec-2026-51-nomad-vulnerable-to-cross-namespace-information-disclosure-in-multiple-endpoints/77929
- https://nvd.nist.gov/vuln/detail/CVE-2024-10975
- https://github.com/hashicorp/nomad/issues/23387
- https://nvd.nist.gov/vuln/detail/cve-2024-1329
- https://nvd.nist.gov/vuln/detail/cve-2023-1782

## 参考项目与文献

- https://developer.hashicorp.com/nomad/docs/configuration
- https://developer.hashicorp.com/nomad/docs/architecture/security
- https://developer.hashicorp.com/nomad/docs/configuration/client
- https://developer.hashicorp.com/nomad/docs/upgrade/upgrade-specific
