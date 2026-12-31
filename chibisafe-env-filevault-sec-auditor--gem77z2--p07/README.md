# Chibisafe .env 自托管文件托管库配置安全审计器

- **项目 ID**：`chibisafe-env-filevault-sec-auditor--gem77z2--p07`
- **所属批次**：`20270101-gem-77z2`（槽位 `P07`）
- **类别**：`C` — 自托管与DevSecOps配置安全审计
- **属性标签**：真实需求证据
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

离线检测 Chibisafe 自托管文件托管平台 `.env` 安全基线的 Python 审计器（CHI-001~CHI-012），覆盖弱 JWT/API 密钥、公开匿名上传、明文 `BASE_URL`、无限速/超大单文件 DoS、S3 明文端点与 CORS 通配风险。

## 真实需求证据

Chibisafe 社区部署频繁出现未设 `SECRET_KEY` 强熵值、开启公开匿名上传导致存储滥用以及反代场景明文 `BASE_URL` 与宽泛 CORS 配置漏洞。

## V0–V3 迭代记录

- **V0**：需求立项、架构设计与参照调研
- **V1**：核心功能/实验脚本与可视化原型实现
- **V2**：自动化单测/12种子基准实验、图表检查与独立评审
- **V3**：响应独立评审 Minor 建议：修复引号感知 `.env` 解析器转义与空主机判断边界，复验自测 `bad=8 good=100` 全部通过。

## 权威参照（≥ 3）

- [Chibisafe Official Documentation & Environment Setup](https://chibisafe.app/docs/intro)
- [OWASP Unrestricted File Upload & Storage Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)
- [OWASP REST Security Cheat Sheet (JWT & Rate Limiting)](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)
