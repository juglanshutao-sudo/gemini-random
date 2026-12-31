# Node-RED 工业/IoT 编排平台 settings.js 静态安全配置审计器

- **项目编号**: `nodered-settings-js-sec-auditor--gem79b4--p10`
- **所属批次**: `20270101-gem-79b4` (`P10`, 类别 `C`)
- **探索研发**: 否 | **真实需求证据**: 是 | **独立评审数**: 1

## 项目简介
零依赖 Python Node-RED settings.js 静态安全审计器（NRD-001~009），采用括号深度块提取器解析嵌套对象，检测未鉴权编辑器、明文口令、危险 Node.js 模块暴露（含 node: 前缀）及缺省 0.0.0.0 暴露。

## 真实需求证据
Node-RED 广泛用于工业 IoT 与家庭自动化，未启用 adminAuth、credentialSecret: false、在 functionGlobalContext 暴露 child_process/fs 或开放 externalModules allowList: ['*'] 多次导致公网 RCE 事件。

## 验证与运行方式
- 入口文件: `audit_nodered.py`
- 验证命令: `python3 audit_nodered.py --self-test`

## V2 独立评审与 V3 修复复验
Reviewer-B 审阅结论 NEEDS_FIX → V3 已用括号深度解析器替换 [^}]*、将 allowList 严格限定于 externalModules 块、支持 node: 前缀、拦截缺省 uiHost 无 HTTPS 暴露并新增非 bcrypt 明文口令告警 NRD-009。

## 权威参照
- [Node-RED Official Documentation — Securing Node-RED](https://nodered.org/docs/user-guide/runtime/securing-node-red)
- [Node-RED Documentation — Configuration (settings.js)](https://nodered.org/docs/user-guide/runtime/configuration)
- [OWASP IoT & Industrial Control Security Top 10](https://owasp.org/www-project-internet-of-things/)
