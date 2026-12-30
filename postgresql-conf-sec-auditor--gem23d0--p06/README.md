# PostgreSQL postgresql.conf 安全加固离线审计 CLI (`P06`)

- **批次**：`20261230-gem-23d0` · **类别**：`C` (离线安全配置审计 CLI) · **入口**：`postgresql_auditor.py`
- **独立评审数**：1 · **状态**：已完成 (`V3`)
- **需求证据**：针对真实运维/安全工程高频配置失误与已知 CVE/CWE 风险（已通过离线对抗用例验证）。

## 简介

离线审计 postgresql.conf（区别于 pg_hba.conf），检测 TLS 关闭、弱 ssl_min_protocol_version、顺序敏感的 OpenSSL ssl_ciphers 弱套件、md5/plain 密码加密、宽泛 listen_addresses 与审计日志缺失。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：独立评审 #2 发现 1 项 MAJOR（!3DES 子串匹配导致 RC4:MD5:!3DES 与 !3DES:+3DES 绕过，小写 !3des 误报）及 MINOR（SSLv2 与 plain 密码加密漏检）。
- **V3 修复与复验**：V3 实现大小写不敏感、令牌顺序敏感的 OpenSSL ssl_ciphers 解析器，并补齐 SSLv2、plain 与 0.0.0.0/:: 监听检测，V3 对抗自测全通过。

## 权威参照

- [PostgreSQL Official Docs — Secure TCP/IP Connections with SSL](https://www.postgresql.org/docs/current/ssl-tcp.html)
- [CIS PostgreSQL Benchmark](https://www.cisecurity.org/benchmark/postgresql)
- [PostgreSQL Official Docs — Password Authentication (scram-sha-256)](https://www.postgresql.org/docs/current/auth-password.html)
