# Woodpecker CI 自托管流水线 .env 安全审计器

- **项目编号**：`woodpecker-env-ci-sec-auditor--gem53y5--p10`（P10 / 批次 `20261231-gem-53y5`）
- **分类**：C · 真实需求驱动的工程安全审计与协议调试
- **入口文件**：`audit_woodpecker.py`
- **独立评审数**：1

## 项目摘要

审计 Woodpecker CI 服务端/代理 .env 配置，检测代理共享密钥强度、开放注册范围、特权插件通配符、远程 gRPC TLS、PostgreSQL/MySQL 凭据与 Forge OAuth 密钥（self-test 9/0）。

## 真实需求证据

自托管 Woodpecker CI 社区安全通报高频涉及弱 WOODPECKER_AGENT_SECRET、无组织限制开启 WOODPECKER_OPEN=true、特权插件通配符及明文远程 gRPC 代理连接。

## 迭代记录（V0—V3）

1. **V0**：完成历史 832 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值实验验证。
3. **V2**：组织 1 名独立只读评审员审查代码、边界条件与统计公平性。
4. **V3**：采纳独立评审员 B 意见：兼容 Go MySQL DSN 解析、修复 IPv6 `[::1]:9000` gRPC 误报、拦截 `WOODPECKER_ORGS=*` 开放注册通配并对齐文档说明，重跑 --self-test 通过（9/0）。

## 权威参照（≥ 3 项）

- [Woodpecker CI Docs — Server & Agent Configuration](https://woodpecker-ci.org/docs/administration/configuration/server)
- [Woodpecker CI GitHub Repository](https://github.com/woodpecker-ci/woodpecker)
- [OWASP Top 10 CI/CD Security Risks](https://owasp.org/www-project-top-10-ci-cd-security-risks/)
