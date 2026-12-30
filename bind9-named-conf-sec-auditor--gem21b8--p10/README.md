# ISC BIND 9 named.conf DNS 服务器离线安全基线审计工具

- **项目 ID**：`bind9-named-conf-sec-auditor--gem21b8--p10`
- **所属批次**：`20261230-gem-21b8`（槽位 `P10`）
- **分类**：C — 安全审计与配置治理
- **定位与评审**：含真实需求证据（1 名独立评审）
- **入口文件**：`bind9_sec_audit.py`

## 项目简介

离线审计 ISC BIND 9 named.conf 的 DNS 安全基线 CLI，采用单遍词法扫描安全剥离 //、# 与 /* */ 注释，检查开放递归、区传送（allow-transfer）、版本指纹隐藏、DNSSEC 校验及 RRL 限速配置。

## 真实需求证据

公网开放递归 DNS 解析器与未受限 AXFR 区传送长期是 DNS 放大 DDoS 攻击与内网拓扑泄露的主要入口，在发布前离线审计 named.conf 安全基线是基础设施安全运维的标准环节。

## 运行与验证

运行 `python3 bind9_sec_audit.py --self-test` 或 `python3 bind9_sec_audit.py /etc/bind/named.conf`。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2 发现 2 个 MAJOR 缺陷：权威-only 服务器显式设置 recursion no; 时仍误报未限制 allow-recursion；多正则顺序剥离注释在 // /* 组合下破坏后续有效配置；另建议检测 allow-transfer { 0.0.0.0/0; } 与 responses-per-second 0。
- **V3**：重构为单遍词法扫描注释剥离器，准确豁免 recursion no; 权威服务器并补齐 allow-transfer 0.0.0.0/0 与 responses-per-second 0 检测，--self-test 全量 PASS（bad=6, good=0, comment_and_auth_only=PASS）。

## 权威参照

- [ISC BIND 9 Administrator Reference Manual — Security Considerations](https://bind9.readthedocs.io/en/latest/security.html)
- [CIS Benchmark for ISC BIND DNS Server](https://www.cisecurity.org/benchmark/bind)
- [CISA / US-CERT — DNS Amplification Attacks (TA13-088A)](https://www.cisa.gov/news-events/alerts/2013/03/29/dns-amplification-attacks)
