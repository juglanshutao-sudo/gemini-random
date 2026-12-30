# Dovecot 邮件服务器 dovecot.conf 离线安全基线审计工具

- **项目 ID**：`dovecot-conf-sec-auditor--gem22c9--p10`
- **所属批次**：`20261230-gem-22c9`（槽位 `P10`）
- **分类**：C — 安全审计与配置治理
- **定位与评审**：含真实需求证据（1 名独立评审）
- **入口文件**：`dovecot_sec_audit.py`

## 项目简介

离线审计 Dovecot dovecot.conf 的 IMAP/POP3 邮件安全基线 CLI，采用顶层作用域与括号深度平衡块提取器，检查 ssl=required、disable_plaintext_auth、ssl_min_protocol（含 SSLv2）、证书密钥配置、匿名机制与明文 143/110 监听端口。

## 真实需求证据

自建邮件系统中 Dovecot 若保留明文 IMAP/POP3 监听或降级 TLS 协议会直接暴露邮箱明文口令与历史邮件内容，离线基线审计是邮件基础设施合规的关键环节。

## 运行与验证

运行 `python3 dovecot_sec_audit.py --self-test` 或 `python3 dovecot_sec_audit.py /etc/dovecot/dovecot.conf`。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2 发现 3 个 MAJOR 缺陷：DOV-005 正则遇嵌套花括号失效、inet_listener imap 省略 port= 时未按默认 143 端口告警、以及 DOV-003 遗漏 SSLv2。
- **V3**：实现括号深度平衡 extract_named_blocks 提取器，对省略 port= 的 imap/pop3 块按默认明文端口 143/110 审计并补齐 SSLv2 禁用清单，--self-test 全量 PASS（bad=6, good=0, nested_braces_and_default_port=PASS）。

## 权威参照

- [Dovecot Official Docs — SSL Configuration & Hardening](https://doc.dovecot.org/configuration_manual/howto/ssl_configuration/)
- [Dovecot Official Docs — Authentication Mechanisms Security](https://doc.dovecot.org/configuration_manual/authentication/authentication_mechanisms/)
- [Mozilla Server Side TLS Guidelines](https://wiki.mozilla.org/Security/Server_Side_TLS)
