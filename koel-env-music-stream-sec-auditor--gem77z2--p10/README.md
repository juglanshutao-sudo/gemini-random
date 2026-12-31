# Koel .env 自托管音乐流媒体服务配置安全审计器

- **项目 ID**：`koel-env-music-stream-sec-auditor--gem77z2--p10`
- **所属批次**：`20270101-gem-77z2`（槽位 `P10`）
- **类别**：`C` — 自托管与DevSecOps配置安全审计
- **属性标签**：真实需求证据
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

离线扫描 Koel（Laravel 开源自托管音乐流媒体）`.env` 配置的安全审计器（KOE-001~KOE-012），覆盖 `APP_DEBUG=true`、弱/缺失 `APP_KEY` 与 `JWT_SECRET`、`FORCE_HTTPS=false`、明文 `APP_URL`、数据库弱密/无 TLS 与不安全媒体根路径。

## 真实需求证据

Koel 自托管部署常见问题包括生产环境遗留 `APP_DEBUG=true` 泄露完整环境变量栈、`FORCE_HTTPS=false` 导致认证令牌明文传输以及默认示例数据库密码未替换。

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：响应独立评审 Minor 建议：修复引号感知 `.env` 解析器转义与空主机判断边界，复验自测 `bad=9 good=100` 全部通过。

## 权威参照（≥ 3）

- [Koel Official Configuration & Environment Reference](https://docs.koel.dev/)
- [Laravel Deployment & Security Best Practices](https://laravel.com/docs/deployment)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
