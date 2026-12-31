# Headscale 自托管 Tailscale 控制面 config.yaml 安全审计器

- **项目 ID**：`headscale-yaml-vpn-sec-auditor--gem59e2--p07`
- **所属批次**：`20261231-gem-59e2`（P07）
- **分类**：C · 自托管配置与前端安全离线审计工具
- **入口文件**：`audit_headscale.py`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

Python CLI，离线审计 Headscale 控制面 `config.yaml`（12 条规则 `HS-001`~`HS-012`），检测明文 `server_url`、未加密 gRPC 管理端口通配符暴露、Prometheus 指标公网监听、Noise 私钥临时目录存放、远程 Postgres TLS/弱口令、OIDC 域限制缺失、HTTP DERP 映射、默认放行 ACL 及 trace 日志泄露。

## 真实需求证据

Headscale 运维者将私有 Tailscale 控制面暴露至公网时，常因配置 `grpc_allow_insecure: true` 叠加 `0.0.0.0:50443`、未配置 OIDC `allowed_domains`/`allowed_groups` 或缺失 ACL `policy.path` 而面临控制面越权与内网横向移动风险。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 B 审核 PASS_WITH_FIXES：建议增加 `as_bool()` 解析字符串布尔值、校验 `derp.urls` 是否为 `list`、将 `/var/tmp/` 纳入 Noise 私钥检查并在 `main()` 优雅捕获 `yaml.YAMLError`。
- **V3**：补充 `as_bool()`、`isinstance(raw_urls, list)`、`/var/tmp/` 校验及 `yaml.YAMLError` 退出码 2 错误处理；复跑 `--self-test` 全通过（bad_findings=12, ok_score=100）。

## 权威参照（≥ 3 项）

- [Headscale Official Documentation — Configuration Reference](https://headscale.net/stable/ref/configuration/)
- [Headscale Official Documentation — ACL & Policy Management](https://headscale.net/stable/ref/acls/)
- [Headscale Official Documentation — OIDC Authentication](https://headscale.net/stable/ref/oidc/)
