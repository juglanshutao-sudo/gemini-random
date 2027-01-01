# NetBox (configuration.py) DCIM/IPAM 离线 AST 安全配置审计器

- **批次编号**：`20270102-gem-102z8`（`P06` / `gem102z8`）
- **项目目录**：`netbox-config-ipam-sec-auditor--gem102z8--p06`
- **分类**：`C` — 真实需求安全审计与工程工具
- **入口文件**：`audit_netbox.py`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

基于 Python ast 模块的零执行离线安全审计器，安全解析 NetBox configuration.py，精准识别 15 类风险（含 DEBUG 布尔与整型真值检测、环境变量读取白名单校验、IPv6 回环 [::1] 识别、ALLOWED_HOSTS 通配符、Redis/PostgreSQL 凭证硬编码与语法错误防护）。

## 真实需求证据

真实网络基础设施安全需求：NetBox 集中存储全网 IPAM、机柜与凭证元数据，其 Python 配置文件 configuration.py 若残留 DEBUG=True/1、硬编码 SECRET_KEY 或数据库密码、ALLOWED_HOSTS=['*']、禁用 LOGIN_REQUIRED 或弱加密配置，将导致核心网络拓扑暴露。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：根据独立评审（Reviewer-B）收紧 _is_env_call() 白名单仅认可 os.environ.get / os.getenv / environ.get / read_secret，将 [::1] 加入 LOOPBACK_HOSTS，并扩展 DEBUG 规则检测整型真值（如 DEBUG = 1）。复验自测 PASS（insecure_findings=15, hardened_score=100, syntax_guard=OK）。

## 运行与复验方式

```bash
python3 audit_netbox.py --self-test
```

## 权威参照（References）

- [NetBox Official Documentation — Configuration Parameters](https://netboxlabs.com/docs/netbox/en/stable/configuration/)
- [Django Deployment Checklist — Security Settings](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
- [CIS Benchmarks & OWASP ASVS Configuration Guidelines](https://owasp.org/www-project-application-security-verification-standard/)
