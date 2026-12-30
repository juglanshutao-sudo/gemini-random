# GitLab Omnibus gitlab.rb 静态安全审计器

- **项目 ID**：`gitlab-rb-omnibus-sec-auditor--gem37f4--p06`
- **所属批次**：`20261231-gem-37f4`（槽位 `P06`，类别 `C` — 真实运维安全审计与协议调试工具）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`audit_gitlab_rb.py`
- **独立评审**：1 名独立只读评审员

## 项目简介
静态扫描 GitLab Omnibus 主配置文件 gitlab.rb，检测非 HTTPS external_url、关闭 HTTP→HTTPS 重定向、过短 HSTS max-age、公开注册、Prometheus/PostgreSQL 通配监听与硬编码密钥等 8 类高危项。

## 真实需求证据
自托管 GitLab Omnibus 实例长期是企业源代码与 CI/CD 密钥核心资产，公开注册与数据库/监控端口暴露是真实攻防中的高频初始访问向量。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审指出引号内 # 被误剥离、空字符串密码误报、ENV.fetch 未识别及 hsts_max_age=1 未拦截；V3 改用引号感知解析、支持 ENV.fetch/ENV[...]、强制 hsts_max_age>=15768000 并兼容 Ruby 无等号 external_url DSL，自测通过（insecure=8, hardened=0）。

## 权威参照
- [GitLab Docs — Omnibus GitLab SSL & NGINX Settings](https://docs.gitlab.com/omnibus/settings/nginx.html)
- [GitLab Docs — Security Hardening for Self-Managed Instances](https://docs.gitlab.com/ee/security/)
- [CIS Benchmark & OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
