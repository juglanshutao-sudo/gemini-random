# GoatCounter 自托管统计服务 (systemd/.env) 离线安全配置审计器

- **项目编号**：`goatcounter-analytics-sec-auditor--gem100x6--p06`
- **所属批次**：`20270102-gem-100x6`（槽位 `P06`，类别 `C · 工程安全审计与离线调试`）
- **入口文件**：`goatcounter_auditor.py`
- **独立评审人数**：1 名（已完成 V0—V3 迭代闭环）

## 项目简介

零依赖 Python CLI 离线审计 GoatCounter 自托管分析服务的 systemd Unit 与 .env 配置，覆盖公网明文监听、-tls none、PostgreSQL 远端缺失/禁用 sslmode、调试标志与凭据泄露等 9 项安全规则。

## 真实需求证据

GoatCounter 是轻量隐私分析常用自托管组件，生产部署中常将 systemd 启动参数与 .env 混配，易出现 -tls none 公网裸奔或远端 PostgreSQL 连接未强制 sslmode 的真实安全隐患。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 1 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：应用 Reviewer-B（PASS_WITH_FIXES）修复：CLI 标志分支增加 not is_env_assign 防误判、新增 _safe_urlparse/unquote/parse_qs 与远端 PostgreSQL 缺失 sslmode 告警（GC-006 MEDIUM）；2/2 自测与对抗用例全部通过。

## 权威参照

- [GoatCounter Official Documentation: Self-Hosting & CLI Flags](https://www.goatcounter.com/help/start)
- [GoatCounter GitHub Repository](https://github.com/arp242/goatcounter)
- [OWASP Server-Side Configuration Hardening Cheat Sheet](https://cheatsheetseries.owasp.org/)
