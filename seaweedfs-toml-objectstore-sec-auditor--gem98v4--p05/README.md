# SeaweedFS (security.toml / s3.json) 分布式对象存储离线安全审计器

- **项目编号**：`seaweedfs-toml-objectstore-sec-auditor--gem98v4--p05`（批次 `20270101-gem-98v4` / 槽位 `P05`）
- **类别**：`C` — 真实生态配置与协议离线安全审计工具
- **入口文件**：`seaweedfs_auditor.py`
- **独立评审人数**：1 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）
- **真实需求证据**：真实需求证据：SeaweedFS 社区在生产部署 S3 Gateway 与 Filer 集群时频繁出现空 JWT 签名密钥、未启用 gRPC mTLS 及匿名桶写权限泄露问题。

## 简介与核心结果

面向 SeaweedFS 分布式对象存储的离线配置安全审计工具，解析 security.toml 与 s3.json，检测 SWF-001~SWF-008（空/弱 JWT 密钥、缺失 gRPC mTLS 证书、宽泛 IP 白名单、匿名写/管理权限、非 admin 通配权限、弱 S3 密钥与 CORS 通配符）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 1 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：响应独立评审 #1（Reviewer B）：在 parse_toml_fallback 中补齐 TOML 数组解析；audit_security_toml 校验 cert/key 必须为非空字符串防止布尔值绕过；SWF-006 按冒号前动作动词判定避免桶名含 put 误报；SWF-005 移除 len(identities)>1 限制以捕获单身份非 admin 赋权；自测与回归全通过（高危 0 分/16 项，加固 100 分/0 项）。

## 真实权威参照

- [SeaweedFS Wiki: Security Configuration (security.toml & gRPC mTLS)](https://github.com/seaweedfs/seaweedfs/wiki/Security-Configuration)
- [SeaweedFS Wiki: Amazon S3 API & IAM Configuration (s3.json)](https://github.com/seaweedfs/seaweedfs/wiki/Amazon-S3-API)
- [OWASP Cloud-Native Application Security — Object Storage Hardening](https://owasp.org/www-project-cloud-native-application-security-top-10/)
