# GlitchTip 自托管错误追踪平台 .env 安全审计器

- **项目 ID**：`glitchtip-env-errtrack-sec-auditor--gem52x4--p10`
- **所属批次**：`20261231-gem-52x4`（槽位 `P10`）
- **类别**：C · 真实需求安全审计与协议调试工具
- **入口文件**：`audit_glitchtip.py`
- **独立评审份数**：1（状态：已完成 V3）
## 项目概述

针对 GlitchTip 自托管错误追踪环境的 9 项 .env 安全基线审计工具，校验 Django SECRET_KEY、DEBUG、PostgreSQL sslmode、HTTPS 域名、ALLOWED_HOSTS、开放注册/建组开关、rediss:// 强口令认证与邮件 TLS；--self-test 实测 insecure=9 / hardened=0。

## V0—V3 迭代与评审修复记录

- **V0**：完成历史 816 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码、单元测试/对照实验与首轮运行验证。
- **V2**：组织 1 名独立只读评审员完成代码、边界条件与统计严谨性审计。
- **V3**：采纳独立评审 [HIGH] 意见：修复 export 前缀与行内 # 注释绕过 GLTP-002 的漏洞，补齐 ALLOWED_HOSTS 子域通配检测、GLTP-008 Redis 弱口令强度检查、布尔值 off 兼容与 GLITCHTIP_DOMAIN 的 urlparse 校验，并对抗复验通过。

## 权威参照

- [GlitchTip Docs — Installation & Configuration](https://glitchtip.com/documentation/install)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [Django Security Documentation](https://docs.djangoproject.com/en/stable/topics/security/)
