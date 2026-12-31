# Etherpad Lite 自托管协作文档 settings.json 安全配置审计器

- **项目编号**: `etherpad-settings-json-sec-auditor--gem79b4--p06`
- **所属批次**: `20270101-gem-79b4` (`P06`, 类别 `C`)
- **探索研发**: 否 | **真实需求证据**: 是 | **独立评审数**: 1

## 项目简介
支持 JSONC 注释与尾随逗号的零依赖 Etherpad settings.json 静态安全审计器（ETH-001~008），涵盖鉴权、授权、明文监听、弱口令、版本号泄露与 sessionKey 强度检测。

## 真实需求证据
自托管 Etherpad Lite 实例在运维部署时常因 JSONC 注释配置遗留 requireAuthentication=false、默认明文 admin 密码、弱/缺失 sessionKey 或暴露 enableAdminUITests 导致未授权文档泄露与管理面接管。

## 验证与运行方式
- 入口文件: `audit_etherpad.py`
- 验证命令: `python3 audit_etherpad.py --self-test`

## V2 独立评审与 V3 修复复验
Reviewer-B 审阅结论 PASS_WITH_FIX → V3 已将尾随逗号清理改为字符串安全词法扫描，补充缺失/空 sessionKey 告警及大小写不敏感弱口令 CRITICAL 分级。

## 权威参照
- [Etherpad Lite Official GitHub — settings.json.template](https://github.com/ether/etherpad-lite/blob/develop/settings.json.template)
- [Etherpad Documentation — Authentication & Authorization](https://docs.etherpad.org/)
- [CIS Node.js & Web Application Hardening Benchmarks](https://www.cisecurity.org/)
