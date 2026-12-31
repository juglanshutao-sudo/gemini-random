# Matrix Conduit 服务器 conduit.toml 静态安全配置审计器

- **项目编号**：`matrix-conduit-toml-sec-auditor--gem80c5--p05`（批次 `20270101-gem-80c5` / 槽位 `P05`）
- **类别**：Category C | **探索项目**：否 | **真实需求证据**：是 | **独立评审数**：1
- **入口文件**：`audit_conduit.py`

## 项目简介
零依赖 Python CLI 静态安全审计器，覆盖 7 条 Matrix Conduit 核心安全规则（CND-001~007），检测开放无令牌注册、公网无 TLS 监听、IPv6 [::1] 解析、弱日志级别与请求体上限滥用。

## 真实需求证据
自托管 Matrix Conduit (Rust Homeserver) 部署中，开放 allow_registration 且缺少 registration_token、绑定 0.0.0.0 暴露无 TLS 内网端口、启用明文调试日志或过大 max_request_size 是常见高危运维错误，易导致垃圾账号注册滥用、DoS 与凭证泄漏。

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 1 名评审员）。
- **V3**：Reviewer-B 审阅结论 PASS_WITH_MINOR → V3 已增加 not isinstance(mrs, bool) 类型守卫、收紧 log 级别正则避免子串误报、剥离 IPv6 [::1] 方括号，自测全过（insecure=7, hardened=0）。

## 权威参照（≥ 3 项）
- [Matrix Conduit Official Deployment & Configuration Guide](https://docs.conduit.rs/deploying/generic.html)
- [Matrix Conduit Example conduit.toml Reference](https://gitlab.com/famedly/conduit/-/blob/next/conduit-example.toml)
- [OWASP Configuration & Deployment Management Testing](https://owasp.org/www-project-web-security-testing-guide/)
