# Vaultwarden .env / config.json 注册、Admin Token、SMTP 与 Rocket TLS 安全审计器

- **槽位 / 批次**: `P06` / `20261230-g20z`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线审计 Vaultwarden .env 与 config.json 配置文件，检测开放公开注册（SIGNUPS_ALLOWED）、明文或畸形 ADMIN_TOKEN（强制完整 Argon2 PHC 含盐与哈希段）、明文 http:// DOMAIN、密码提示泄露、SMTP_SECURITY=off / 证书校验关闭与未配有效 ROCKET_TLS 的通配绑定，输出 Text/JSON/SARIF 2.1.0。

## 核心机制

实现引号感知的行内 # 注释剥离、基于 ipaddress 的 IPv4/IPv6/IPv4-mapped 通配地址归一化与完整 Argon2 PHC 正则校验，封堵伪造前缀与空 ROCKET_TLS={} 绕过。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，封堵行内注释绕过、截断 Argon2 伪前缀、::ffff:0.0.0.0 通配绑定与空 ROCKET_TLS={}，并补齐 SMTP_ACCEPT_INVALID_CERTS/HOSTNAMES 规则，加固配置零误报。

## V2 独立对抗评审整改摘要

- 剥离未加引号的行内 # 注释并将 ARGON2_RE 收紧至必须包含盐与哈希两段。
- 通过 ipaddress 识别 ::ffff:0.0.0.0/* 通配绑定、校验 ROCKET_TLS certs+key 完整性，新增 SMTP_ACCEPT_INVALID_CERTS/HOSTNAMES 与 INVITATIONS_ALLOWED 规则。

## 公开可核验需求证据

- https://github.com/dani-garcia/vaultwarden/security/advisories/GHSA-69q9-v8p6-xvx3
- https://nvd.nist.gov/vuln/detail/CVE-2026-43914
- https://github.com/advisories/GHSA-w9f8-m526-h7fh
- https://github.com/dani-garcia/vaultwarden/issues/3377
- https://github.com/dani-garcia/vaultwarden/discussions/3458

## 参考项目与文献

- https://github.com/dani-garcia/vaultwarden/security/advisories
- https://github.com/dani-garcia/vaultwarden/security
- https://github.com/dani-garcia/vaultwarden/discussions/6466
