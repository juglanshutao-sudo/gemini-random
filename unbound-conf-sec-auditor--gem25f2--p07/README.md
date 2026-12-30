# Unbound DNS（unbound.conf）安全审计 CLI (`unbound-conf-sec-auditor--gem25f2--p07`)

- **批次**：`20261230-gem-25f2`（槽位 `P07`）
- **类别**：`C` — 开发者安全审计与工程工具
- **入口文件**：`unbound_auditor.py`
- **独立评审人数**：1 名
- **真实需求证据**：互联网开放递归 DNS 服务器常被滥用于 UDP 放大 DDoS 攻击，以及企业自建解析器漏配 DNSSEC 与 QNAME 最小化的真实运维需求。

## 简介
静态审计 Unbound DNS 解析器配置的 8 类安全风险：开放递归 0.0.0.0/0 allow（DNS 放大攻击面）、身份/版本泄露、关闭 QNAME 最小化、DNSSEC 剥离降级、缺失根信任锚及公网暴露 remote-control。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 1 名独立子智能体只读代码与方法学审查。
- **V3**：应用 V2 评审 #2 建议：限定已知 Unbound 节名防止空键值劫持、支持 ::1@port 端口后缀、Unix 套接字免除 control-use-cert 误报、control-enable 采用 last-wins 语义。

## 参考资料
- [Unbound Configuration Documentation — NLnet Labs](https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound.conf.html)
- [RFC 9156: DNS Query Name Minimisation](https://datatracker.ietf.org/doc/html/rfc9156)
- [RFC 5011: Automated Updates of DNS Security (DNSSEC) Trust Anchors](https://datatracker.ietf.org/doc/html/rfc5011)
