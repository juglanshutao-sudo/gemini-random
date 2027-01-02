# KitchenOwl .env 自托管家庭食谱与采购服务安全配置审计器

- **项目编号**：`kitchenowl-env-grocery-sec-auditor--gem108f5--p07`
- **所属批次**：`20270102-gem-108f5`（P07 / 自托管与协议安全审计）
- **入口文件**：`audit_kitchenowl.py`
- **当前阶段**：`V3`（已完成 · 1 名独立评审）

## 项目简介

离线审计 KitchenOwl 自托管服务 `.env` 的安全配置 CLI（规则 KO-001~KO-008），检测弱/默认 JWT_SECRET_KEY（兼容 32 字节十六进制随机密钥）、开放注册、非 HTTPS/无协议头公网 FRONT_URL 与 OIDC_ISSUER、MariaDB/PostgreSQL 弱密码、无 TLS 的 SMTP 与 Flask 调试模式。

## 真实需求证据

KitchenOwl 自托管用户在部署 Docker Compose 时频繁遗留默认 JWT_SECRET_KEY='please change'、公网开启 OPEN_REGISTRATION=true 且未启用 EMAIL_MANDATORY、或以明文 HTTP 配置 FRONT_URL/OIDC_ISSUER，导致会话令牌可伪造及匿名注册滥用。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：1 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用独立评审 MAJOR 修复：修正 _is_weak_secret 使高熵 32+ 字节十六进制密钥（如 openssl rand -hex 32）不再误报 KO-001；修复无协议头公网 URL 绕过 KO-003/KO-004；扩展 KO-005 支持 mariadb 与 DB_URI/SQLALCHEMY_DATABASE_URI；扩展 KO-007 识别 on；增强 parse_env_text 与 main() 异常处理并复验自测。

## 权威参照

- [KitchenOwl Official Self-Hosting & Environment Docs](https://docs.kitchenowl.org/self-hosting/advanced/)
- [KitchenOwl GitHub Repository](https://github.com/TomBursch/kitchenowl)
- [OWASP JSON Web Token Cheat Sheet for Java/Web](https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html)
