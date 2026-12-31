# InvenTree config.yaml / .env 自托管库存系统配置安全审计器

- **项目 ID**：`inventree-config-inventory-sec-auditor--gem77z2--p05`
- **所属批次**：`20270101-gem-77z2`（槽位 `P05`）
- **类别**：`C` — 自托管与DevSecOps配置安全审计
- **属性标签**：真实需求证据
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

离线审计 InvenTree 开源硬件库存管理系统 `.env` 与 `config.yaml` 的 Python 安全审计器（INV-001~INV-012），覆盖 DEBUG 模式、弱 SECRET_KEY、通配 ALLOWED_HOSTS、明文 HTTP、数据库 TLS、Redis 无密码认证、高危插件执行与公开注册风险。

## 真实需求证据

InvenTree 在硬件研发团队自托管部署中常见 `config.yaml` 嵌套 `database:` 块禁用 TLS、默认示例 `SECRET_KEY` 未更换、`INVENTREE_PLUGINS_ENABLED=true` 暴露任意代码执行面以及 `ALLOWED_HOSTS=*` 配置失误。

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：响应独立评审 FAIL 意见：(1) 支持 `config.yaml` 嵌套 `database:` 键映射至 `INVENTREE_DB_*` 与多行 YAML 列表解析；(2) 修复引号感知 `.env` 解析器转义；(3) 收紧 `is_loopback_host('')==False` 并扩展 `on` 为布尔真值；自测 `bad=8 good=100 yaml=5` 全通过。

## 权威参照（≥ 3）

- [InvenTree Official Configuration & Deployment Documentation](https://docs.inventree.org/en/stable/start/config/)
- [Django Deployment Security Checklist](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
