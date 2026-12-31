# Appsmith 自托管内部工具平台 .env 安全审计器

- **项目编号**：`appsmith-env-internaltool-sec-auditor--gem53y5--p06`（P06 / 批次 `20261231-gem-53y5`）
- **分类**：C · 真实需求驱动的工程安全审计与协议调试
- **入口文件**：`audit_appsmith.py`
- **独立评审数**：1

## 项目摘要

针对 Appsmith 自托管 docker.env/.env 的离线安全审计工具，检测加密口令/盐值独立熵值、MongoDB/Redis 认证与 TLS、开放注册域白名单、iframe 沙箱与 frame-ancestors 通配风险（self-test 12/0）。

## 真实需求证据

自托管 Appsmith 部署在社区与企业加固实践中常见 APPSMITH_ENCRYPTION_PASSWORD/SALT 复用或弱值、外部 MongoDB/Redis 缺 TLS、开放注册及关闭 iframe 沙箱等高危风险。

## 迭代记录（V0—V3）

1. **V0**：完成历史 832 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值实验验证。
3. **V2**：组织 1 名独立只读评审员审查代码、边界条件与统计公平性。
4. **V3**：采纳独立评审员 B 意见：新增外部 Redis rediss:// 强制检测、改用 parse_qs 精确解析 MongoDB tls/ssl 参数、支持多令牌 frame-ancestors 通配检测与 ::1 回环识别，重跑 --self-test 通过（12/0）。

## 权威参照（≥ 3 项）

- [Appsmith Docs — Configure Instance Environment Variables](https://docs.appsmith.com/getting-started/setup/instance-configuration)
- [Appsmith GitHub Repository](https://github.com/appsmithorg/appsmith)
- [OWASP Clickjacking Defense Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Clickjacking_Defense_Cheat_Sheet.html)
