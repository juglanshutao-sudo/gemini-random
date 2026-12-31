# Zulip 自托管团队聊天 (settings.py / zulip.conf) AST 离线安全审计器

- **批次 / 槽位**：`20261231-gem-72u6` / `P06`
- **分类**：C · 自托管配置与协议离线安全审计工具
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`audit_zulip.py`

## 项目简介

基于 Python AST 与 INI 解析的零代码执行 Zulip 安全审计工具，静态检测 DEBUG=True、ALLOWED_HOSTS 通配符、DevAuthBackend（含 += 增量赋值）、弱 SECRET_KEY、明文 EXTERNAL_HOST、SMTP TLS/SSL 缺失、远程 PostgreSQL SSL、开放组织注册与限流/2FA 关闭。

## 真实需求证据

Zulip 生产部署运维中，管理员常在 /etc/zulip/settings.py 调试后遗留 DevAuthBackend 或遗漏 EMAIL_USE_TLS（Django 默认 False），引发无密码登录或明文邮件凭证泄露。

## 实测验证结果

python3 audit_zulip.py --self-test 通过：vuln_findings=10, hardened_score=100, ini_findings=1。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 B 评 PASS_WITH_FIXES：指出仅遍历顶层 Assign 会漏检 AnnAssign/AugAssign（如 AUTHENTICATION_BACKENDS += (...)）、EMAIL_USE_TLS 省略时未按 Django 默认 False 告警、协议与主机名判断未做大小写归一化及主程序缺少解析异常捕获。
- **V3 修复与复验**：改用 ast.walk 支持 Assign/AnnAssign/AugAssign 及表达式字符串回退检测 DevAuthBackend，修正 ZUL-006 对省略 TLS 的告警逻辑，统一大小写/IPv6 处理并增加解析异常退出码 2，自测全通过。

## 参考资料

- [Zulip Docs — Production Settings & Security](https://zulip.readthedocs.io/en/latest/production/settings.html)
- [Django Deployment Checklist — Security Settings](https://docs.djangoproject.com/en/stable/howto/deployment/checklist/)
- [Python Standard Library — ast (Abstract Syntax Trees)](https://docs.python.org/3/library/ast.html)
