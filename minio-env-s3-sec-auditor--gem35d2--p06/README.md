# MinIO 对象存储环境变量（minio.env）安全配置审计器

- **项目编号**：`minio-env-s3-sec-auditor--gem35d2--p06`
- **批次与槽位**：`20261231-gem-35d2` / `P06`（类别 C：真实需求安全配置审计与协议调试工具）
- **入口文件**：`minio_auditor.py`
- **独立评审份数**：1
## 摘要

面向 MinIO S3 服务器环境变量配置的安全审计器，检测默认 root 凭据、弱密码、明文 http:// 端点、公开 Prometheus 指标、通配符控制台监听、弱 TLS 版本与缺失自动加密。

## 真实需求证据

MinIO 安全通告与对象存储加固基线指出，默认 minioadmin 凭据、公开指标接口与控制台 0.0.0.0 暴露是自建 S3 集群最频发的安全事故根因。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #2 检出 2 个 MAJOR（大小写敏感导致 tls1.1 漏报；引号值+行内注释解析顺序缺陷）及 1 个 MINOR（--console-address 匹配不够精确）。
- **V3**：改为大小写无关 TLS 1.2/1.3 白名单、重构引号感知注释剥离、精确定位 --console-address 通配符监听并通过 V3 --self-test 2/2。

## 权威参照

- [MinIO Docs — Server Environment Variables](https://min.io/docs/minio/linux/reference/minio-server/settings/core.html)
- [MinIO Docs — Network Encryption (TLS)](https://min.io/docs/minio/linux/operations/network-encryption.html)
- [CIS Benchmarks — Cloud & Object Storage Security](https://www.cisecurity.org/cis-benchmarks)
