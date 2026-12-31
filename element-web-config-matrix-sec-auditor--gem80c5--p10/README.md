# Element Web Matrix 客户端 config.json 静态安全配置审计器

- **项目编号**：`element-web-config-matrix-sec-auditor--gem80c5--p10`（批次 `20270101-gem-80c5` / 槽位 `P10`）
- **类别**：Category C | **探索项目**：否 | **真实需求证据**：是 | **独立评审数**：1
- **入口文件**：`audit_element_web.py`

## 项目简介
零依赖 Python CLI 静态安全审计器，覆盖 7 条 Element Web config.json 安全规则（ELM-001~007），检测明文 HTTP homeserver/identity_server（含旧版 hs_url/is_url 回退）、访客模式开放与全部不安全集成管理器 URL。

## 真实需求证据
企业与科研团队部署自托管 Element Web 客户端时，config.json 中明文 HTTP homeserver/identity_server、开启 disable_guests=false 访客访问、启用不安全集成管理器 URL 或关闭端到端加密默认项会导致消息窃听与钓鱼风险。

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 1 名评审员）。
- **V3**：Reviewer-B 审阅结论 PASS_WITH_MINOR → V3 已移除循环早退 break 确保所有不安全集成 URL 均被报告，并补齐旧版 hs_url/is_url 字段回退检测，自测全过（insecure=7, hardened=0）。

## 权威参照（≥ 3 项）
- [Element Web Official Configuration Documentation (config.md)](https://github.com/element-hq/element-web/blob/develop/docs/config.md)
- [Matrix Client-Server Specification — Security Considerations](https://spec.matrix.org/latest/client-server-api/)
- [OWASP Client-Side Security & Transport Layer Protection](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
