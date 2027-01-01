# Pelican / Pterodactyl 游戏服务器面板 `.env` 离线安全配置审计器

- **项目编号**：`pelican-panel-env-game-sec-auditor--gem90m5--p07`（批次 `20270101-gem-90m5` · 槽位 `P07`）
- **分类**：C · 工程安全/开发运维实用工具
- **配额标签**：真实需求证据
- **入口文件**：`audit_pelican.py`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

面向 Pelican / Pterodactyl 游戏托管面板 Laravel `.env` 的离线安全配置审计 CLI，检出 APP_DEBUG 泄露、非 production 环境、明文 APP_URL、弱/短 APP_KEY、非安全 Cookie、数据库弱口令、Redis 无口令及默认 HASHIDS_SALT（PEL-01..08）。

## 真实需求证据

Pelican/Pterodactyl 面板直接控制宿主机 Wings 守护进程与 Docker 容器，生产环境误留 APP_DEBUG=true 或未设 Redis requirepass 是游戏托管运维常见高危漏洞来源。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：根据独立评审完善 parse_env 对成对引号与行尾 `#` 注释的解析，并在 PEL-07 中补齐 SESSION_DRIVER=redis 的无口令校验。

## 权威参照

- [Pelican Panel Official Documentation](https://pelican.dev/docs/panel/getting-started)
- [Laravel 11 Configuration & Security Best Practices](https://laravel.com/docs/11.x/configuration)
- [Pterodactyl Panel Security & Environment Guide](https://pterodactyl.io/panel/1.0/getting_started.html)
