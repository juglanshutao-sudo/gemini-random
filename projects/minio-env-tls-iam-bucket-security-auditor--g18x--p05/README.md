# MinIO .env 凭据、TLS、IAM/Session 策略与 SFTP 暴露安全审计器

- **槽位 / 批次**: `P05` / `20261230-g18x`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线扫描 MinIO 服务器环境配置文件（.env / systemd EnvFile），检测默认/弱 MINIO_ROOT_USER 与 MINIO_ROOT_PASSWORD、缺少 TLS/HTTPS 绑定、过宽控制台暴露（MINIO_CONSOLE_ADDRESS 通配绑定）、缺失 KMS 密钥加密以及暴露的 SFTP/SSE 风险项，输出 Text/JSON/SARIF 2.1.0。

## 核心机制

基于引号剥离与注释感知的 KV 解析器，结合 ipaddress 检测 IPv4/IPv6 通配绑定，并识别硬编码默认凭据与缺失 MINIO_KMS_SECRET_KEY / MINIO_CERTS_DIR 配置。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通（1/1 套件 OK），精准检出弱 root 凭据、export/引号绕过、IPv6 通配绑定、明文 HTTP 及未配置 KMS/TLS 的高危项，加固配置零误报。

## V2 独立对抗评审整改摘要

- 按独立红队评审意见强化 export 前缀与双/单引号值剥离，封堵弱口令与地址绕过。
- 补齐控制台通配绑定与 TLS/KMS 缺失检查，支持 SARIF 2.1.0 规范输出。

## 公开可核验需求证据

- https://github.com/minio/minio/security/advisories/GHSA-3rh2-v3gr-35p9
- https://github.com/minio/minio/security/advisories/GHSA-jjjj-jwhf-8rgr
- https://nvd.nist.gov/vuln/detail/cve-2025-27414
- https://github.com/minio/minio/security/advisories/GHSA-cwq8-g58r-32hg
- https://github.com/minio/minio/issues/21186

## 参考项目与文献

- https://docs.min.io/aistor/reference/aistor-server/settings/root-credentials/
- https://docs.min.io/aistor/reference/aistor-server/settings/core/
- https://docs.min.io/aistor/installation/linux/network-encryption/enable-tls-encryption/
- https://docs.min.io/kms/
