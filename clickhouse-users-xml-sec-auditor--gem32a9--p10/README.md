# ClickHouse users.xml 默认账号、明文密码与网络暴露安全审计器

- **项目编号**：`clickhouse-users-xml-sec-auditor--gem32a9--p10`
- **所属批次**：`20261230-gem-32a9`（槽位 `P10`）
- **类别**：`C` — 安全配置审计与协议合规工程工具
- **入口文件**：`clickhouse_auditor.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

静态解析 ClickHouse users.xml，检测空密码/no_password、明文密码、::/0 与 host_regexp 通配符暴露、default 账号 access_management 提权与 readonly=0 写权限，同时正确豁免 remove="1" 加固写法。

## 真实需求证据

ClickHouse 默认安装包含无密码 default 用户与 ::/0 网络放行，公网暴露后屡次引发数据泄露与勒索事件，急需上线前静态 XML 审计。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #2 指出 <default remove="1"/> 加固写法会触发 CH-001 误报，以及 <host_regexp>.*</host_regexp> 和 access_management=true 漏检。
- **V3 修复复验**：V3 跳过 remove="1"/"true" 删除节点，扩展 CH-003 覆盖 host/host_regexp 通配符并归一化 access_management=true，复验 --self-test 2/2 PASSED。

## 权威参照

- [ClickHouse Docs — Users & Access Management (users.xml)](https://clickhouse.com/docs/en/operations/settings/settings-users)
- [ClickHouse Security Hardening Guide](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings)
- [OWASP Database Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Database_Security_Cheat_Sheet.html)
