# Exim4 MTA exim4.conf 邮件传输安全离线审计 CLI (`P07`)

- **批次**：`20261230-gem-23d0` · **类别**：`C` (离线安全配置审计 CLI) · **入口**：`exim4_auditor.py`
- **独立评审数**：1 · **状态**：已完成 (`V3`)
- **需求证据**：针对真实运维/安全工程高频配置失误与已知 CVE/CWE 风险（已通过离线对抗用例验证）。

## 简介

离线审计 Exim4 主配置段，检测开放中继（relay_from_hosts 通配符与反斜杠续行）、STARTTLS 缺失、弱 TLS 套件/openssl_options、无 TLS 守卫的 SMTP AUTH、keep_environment 通配符与版本横幅泄露。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：独立评审 #2 发现 3 项 MAJOR（未处理反斜杠续行、未剥离行内 # 注释、!def:tls_in_cipher 反向条件绕过 EXM-004）及 MINOR（-no_sslv3 误判通过）。
- **V3 修复与复验**：V3 增加反斜杠逻辑行拼接与行内 # 注释剥离，修复正向 TLS 守卫正则 (?<!\!)def:tls_(in_)?cipher 及 openssl_options +/- 集合求值，对抗自测全通过。

## 权威参照

- [Exim Specification — Main Configuration & TLS](https://www.exim.org/exim-html-current/doc/html/spec_html/ch-encrypted_smtp_connections_using_tlsssl.html)
- [CVE-2016-1531 — Exim keep_environment Privilege Escalation](https://www.exim.org/static/doc/security/CVE-2016-1531.txt)
- [Mozilla Server Side TLS Guidelines](https://wiki.mozilla.org/Security/Server_Side_TLS)
