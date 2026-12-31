# SearXNG 自托管元搜索引擎 settings.yml 安全配置审计器

- **项目 ID**：`searxng-yml-metasearch-sec-auditor--gem59e2--p10`
- **所属批次**：`20261231-gem-59e2`（P10）
- **分类**：C · 自托管配置与前端安全离线审计工具
- **入口文件**：`audit_searxng.py`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

Python CLI，离线审计 SearXNG `settings.yml` 安全配置（10 条规则 `SXNG-001`~`SXNG-010`），检测默认/低熵 `secret_key`、禁用上游 TLS 校验证书、调试模式开启、限流器关闭、`GET` 泄露搜索词、明文外部 `base_url`、无认证/明文远程 Redis/Valkey 及无限流 `image_proxy` SSRF 风险。

## 真实需求证据

SearXNG 自托管部署文档与社区高频事故显示，许多实例保留了模板默认的 `secret_key: ultrasecretkey`、关闭 `server.limiter` 且启用 `image_proxy` 或使用 `method: GET`，导致实例被爬虫滥用、上游 IP 遭封禁或隐私查询词泄露进反向代理日志。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 B 审核 PASS_WITH_FIXES：建议新增 `as_bool()` 处理 YAML 字符串布尔值、拆分普通主机与 Redis/Valkey 容器主机判断、为 `secret_key` 增加字符多样性检查并优雅捕获 `yaml.YAMLError`。
- **V3**：引入 `as_bool()`、拆分 `is_local_host()` 与 `is_local_cache_host()`、增加 `len(set(skey)) < 8` 低熵检测及 `yaml.YAMLError` 退出码 2 处理；复跑 `--self-test` 全通过（bad_findings=10, ok_score=100）。

## 权威参照（≥ 3 项）

- [SearXNG Official Documentation — settings.yml Server & Security](https://docs.searxng.org/admin/settings/settings_server.html)
- [SearXNG Official Documentation — Bot Detection & Limiter](https://docs.searxng.org/admin/searx.limiter.html)
- [OWASP Server-Side Request Forgery (SSRF) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
