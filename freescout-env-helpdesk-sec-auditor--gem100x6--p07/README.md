# FreeScout 自托管客服工单系统 (.env) 离线安全配置审计器

- **项目编号**：`freescout-env-helpdesk-sec-auditor--gem100x6--p07`
- **所属批次**：`20270102-gem-100x6`（槽位 `P07`，类别 `C · 工程安全审计与离线调试`）
- **入口文件**：`freescout_auditor.py`
- **独立评审人数**：1 名（已完成 V0—V3 迭代闭环）

## 项目简介

零依赖 Python CLI 离线审计 Laravel 架构的 FreeScout 客服工单系统 .env 配置，覆盖 APP_DEBUG、低熵/默认 APP_KEY、非 HTTPS APP_URL（含 IPv6 [::1] 放行）、不安全 Session Cookie、明文 SMTP 与弱数据库口令等 10 项高危项。

## 真实需求证据

FreeScout 承载企业客户邮件与工单隐私，社区部署教程与安全公告中高频出现 APP_DEBUG=true 泄露堆栈与环境变量、低熵 APP_KEY 伪造会话及 Cookie 缺少 Secure/HttpOnly 的运维痛点。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 1 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：应用 Reviewer-B（PASS_WITH_FIXES）修复：为 APP_KEY 增加字节去重熵检查（len(set) >= 8），并在 FS-004 中放行 IPv6 回环地址 [::1]；2/2 自测及低熵密钥/IPv6 对抗用例全部通过。

## 权威参照

- [FreeScout Official Installation & Environment Guide](https://github.com/freescout-helpdesk/freescout/wiki/Installation-Guide)
- [Laravel Official Security & Configuration Documentation](https://laravel.com/docs/configuration)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
