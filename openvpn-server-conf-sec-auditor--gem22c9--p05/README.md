# OpenVPN server.conf 离线安全基线审计工具

- **项目 ID**：`openvpn-server-conf-sec-auditor--gem22c9--p05`
- **所属批次**：`20261230-gem-22c9`（槽位 `P05`）
- **分类**：C — 安全审计与配置治理
- **定位与评审**：含真实需求证据（1 名独立评审）
- **入口文件**：`openvpn_sec_audit.py`

## 项目简介

离线审计 OpenVPN server.conf 的安全基线 CLI，支持内联 XML 密钥块（<tls-crypt>/<tls-auth>/<ca>）状态机解析，检测弱加密算法（含 data-ciphers-fallback）、弱 HMAC 摘要、TLS 最低版本、非 root 降权、duplicate-cn 与 script-security。

## 真实需求证据

企业远程接入 VPN 配置中遗留 BF-CBC（Sweet32 漏洞）、缺少 tls-crypt 控制面防护或以 root 权限结合高 script-security 运行极易引发隧道劫持与提权，离线审计 server.conf 在安全合规与运维发布中属于高频刚需。

## 运行与验证

运行 `python3 openvpn_sec_audit.py --self-test` 或 `python3 openvpn_sec_audit.py /etc/openvpn/server.conf`。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2 发现 2 个 MAJOR 缺陷：跳过 <tls-crypt>/<tls-auth> 内联 XML 标签导致合法内联配置误报 OVPN-003 且块内 PEM 内容污染指令字典；以及 OVPN-001 未检查 data-ciphers-fallback。
- **V3**：实现 XML 块状态机解析（准确登记 <tls-crypt>/<tls-auth> 并隔离块内载荷）并补齐 data-ciphers-fallback 审计，--self-test 全量 PASS（bad=7, good=0, inline_xml_and_fallback=PASS）。

## 权威参照

- [OpenVPN Official Docs — Hardening OpenVPN Security](https://community.openvpn.net/openvpn/wiki/Hardening)
- [OpenVPN 2.6 Reference Manual — Data Channel Cipher Negotiation](https://openvpn.net/community-resources/reference-manual-for-openvpn-2-6/)
- [Sweet32 Birthday Attack on 64-bit Block Ciphers (CVE-2016-2183)](https://sweet32.info/)
