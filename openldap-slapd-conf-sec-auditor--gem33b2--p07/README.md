# P07 — OpenLDAP slapd.conf 访问控制与 TLS 安全配置审计器

- **项目 ID**：`openldap-slapd-conf-sec-auditor--gem33b2--p07`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`C`（安全配置审计与协议合规工程工具）
- **入口文件**：`slapd_auditor.py`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

解析 OpenLDAP slapd.conf 续行指令，审计明文/弱哈希 rootpw（拒绝弱 {CRYPT}）、匿名/通配符写与全局读 ACL、security simple_bind=0 明文绑定、ssf>=112 加密强度缺失、TLSVerifyClient never 与 LDAPv2 遗留协议。

## 真实需求证据

企业目录服务（OpenLDAP）因匿名读取全树（to * by anonymous read）、明文 simple_bind=0 或弱口令哈希导致的凭据暴露与内网枚举问题在合规审计中高度频发。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`slapd_auditor.py`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #2 指出 2 项 MAJOR 与 1 项 MINOR：ACL 正则需覆盖 anonymous 及非紧邻 to * ... by */anonymous read，security simple_bind=0 不应被误判为已强制 TLS，ssf 应泛化支持 >=112 且移除弱 {CRYPT}。
- **V3**：V3 修复上述全部规则及正则词边界（修复 * 后 \b 边界漏洞），复验 --self-test 2/2 PASSED 覆盖 LDAP-001 至 LDAP-008 全部 8 条规则。

## 权威参照

- [OpenLDAP Software 2.6 Administrator's Guide — Access Control & Security](https://www.openldap.org/doc/admin26/access-control.html)
- [OpenLDAP slapd.conf(5) Manual Page](https://www.openldap.org/software/man.cgi?query=slapd.conf&sektion=5)
- [CIS Benchmark & NIST SP 800-52 Rev. 2 TLS Guidelines](https://csrc.nist.gov/publications/detail/sp/800-52/rev-2/final)
