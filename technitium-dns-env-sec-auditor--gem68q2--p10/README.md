# Technitium DNS Server Docker / .env 零依赖安全配置审计器

- **项目编号**: `technitium-dns-env-sec-auditor--gem68q2--p10`（批次 `20261231-gem-68q2` · 槽位 `P10`）
- **类别**: C · 真实需求安全审计、协议调试与工程工具
- **入口文件**: `audit_technitium.py`
- **探索研发**: 否
- **真实需求证据**: 是
- **独立评审人数**: 1 名（真实独立子智能体代码与数据核验）

## 项目简介

面向 Technitium DNS Server 的零依赖 Python .env/Docker 安全审计器，支持引号感知解析与 ipaddress 非回环 IP 识别，覆盖弱管理员密码（TD-01）、开放递归解析（TD-02）、非回环明文管理台（TD-03）、关闭 HTTP→HTTPS 重定向（TD-04）、明文上游转发协议（TD-05）、关闭 RFC 9156 QNAME 最小化（TD-06）与明文 DoH（TD-07）。

## 真实需求证据

开源权威/递归 DNS 服务器 Technitium DNS 在容器化自托管部署中若误配弱管理员密码、DNS_SERVER_RECURSION=Allow（开放递归放大 DDoS）、非回环明文管理面板、明文 UDP 上游转发、关闭 QNAME 最小化或开启明文 DNS-over-HTTP，极易引发滥用与劫持，需要部署前静态配置审计 CLI。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 独立评审员 B 评 PASS WITH ISSUES：指出引号+行尾注释解析问题；TD-03 仅检查 0.0.0.0/:: 未拦截绑定局域网/公网 IP（如 192.168.1.10）的明文 HTTP；self_test 未覆盖 TD-04。
- **V3**: 升级引号感知解析器；TD-03 引入 ipaddress.ip_address 识别所有非回环绑定地址；在 self_test 中新增 TD-04 与非回环局域网 IP 回归用例并全部通过。

## 权威参考资料

- [Technitium DNS Server Official GitHub & Docker Environment Variables](https://github.com/TechnitiumSoftware/DnsServer)
- [IETF RFC 9156 — DNS Query Name Minimisation to Improve Privacy](https://datatracker.ietf.org/doc/html/rfc9156)
- [US-CERT / CISA Alert TA13-088A — DNS Amplification Attacks](https://www.cisa.gov/news-events/alerts/2013/03/29/dns-amplification-attacks)
