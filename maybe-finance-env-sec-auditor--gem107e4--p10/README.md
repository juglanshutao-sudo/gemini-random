# Maybe Finance 自托管 Rails .env 配置安全审计器

- **项目 ID**：`maybe-finance-env-sec-auditor--gem107e4--p10`
- **批次 / 槽位**：`20270102-gem-107e4` / `P10`
- **类别**：`C`（实用工程安全审计与工具）
- **入口文件**：`maybe_audit.py`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

面向自托管 Maybe Finance `.env` 文件的单遍引号/转义感知安全审计 CLI（8 条规则 MAYBE-001~008），校验十六进制高熵 `SECRET_KEY_BASE`、数据库密码、Rails 生产模式、TLS 强制、日志脱敏、回环域名与通配绑定。

## 真实需求证据

个人财务自托管应用 Maybe Finance 涉及高敏银行账单与净资产数据，官方 Docker Compose 部署模板要求用户手动替换 `SECRET_KEY_BASE`、`POSTGRES_PASSWORD` 并关闭公开注册（`DISABLE_SIGNUPS=true`），社区频发因默认密钥或开放注册导致的隐私泄露风险。

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 1 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-B 修复：重写单遍引号/转义感知 dotenv 解析器（支持引号后注释与无空格 `#`）、用 `urlparse` 精确提取 `APP_DOMAIN` 主机名消除 `notlocalhost.example.com` 误报、规范化 `[::]:3000` 绑定地址并强化 `SECRET_KEY_BASE` 十六进制与熵值校验；自测全过。

## 权威参照（References）

- [Maybe Finance Self-Hosting Guide (maybe-finance/maybe)](https://github.com/maybe-finance/maybe)
- [Ruby on Rails Security Guide](https://guides.rubyonrails.org/security.html)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
