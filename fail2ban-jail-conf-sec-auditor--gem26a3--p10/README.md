# Fail2ban jail.conf / jail.local 防爆破配置安全审计器

- **项目 ID**：`fail2ban-jail-conf-sec-auditor--gem26a3--p10`
- **所属批次**：`20261230-gem-26a3`（槽位 `P10`）
- **类别**：`C` — 真实运维安全与配置合规审计工具
- **状态**：`已完成 (V3)`
- **独立评审人数**：`1`
- **主入口**：`fail2ban_auditor.py`

## 简介

离线审计 Fail2ban jail.conf/jail.local 中的 6 类防爆破配置缺陷（[sshd] 显式或继承 [DEFAULT] 禁用、宽泛 ignoreip 含 0.0.0.0/0 与非回环 /8、复合时长过短 bantime/findtime、过大 maxretry、dummy 非阻断动作）。

## 真实需求证据

真实服务器运维痛点：Fail2ban 在 [DEFAULT] 默认关闭或误配宽 ignoreip、极短 bantime 时会静默失效，导致 SSH 持续暴露于暴力破解。

## V2 独立评审与 V3 修复复验

独立评审 #2 发现 2 个 MAJOR（1m30s 复合时长漏检、[DEFAULT] enabled=false 继承漏检）及 1 个 MINOR（/8 CIDR 匹配）；V3 已全部修复并豁免 127.0.0.1/8 回环地址，--self-test PASS。

## 权威参考资料

- [Fail2ban Manual & Jail Configuration](https://www.fail2ban.org/wiki/index.php/MANUAL_0_8)
- [Fail2ban GitHub Official Repository](https://github.com/fail2ban/fail2ban)
- [SSH Hardening Guidelines — Mozilla Infosec](https://infosec.mozilla.org/guidelines/openssh)
