# Atuin Shell History Sync Server (server.toml/.env) 离线安全配置审计器

- **项目编号**：`atuin-toml-shell-sync-sec-auditor--gem100x6--p05`
- **所属批次**：`20270102-gem-100x6`（槽位 `P05`，类别 `C · 工程安全审计与离线调试`）
- **入口文件**：`atuin_auditor.py`
- **独立评审人数**：1 名（已完成 V0—V3 迭代闭环）

## 项目简介

零依赖 Python CLI 离线审计自托管 Atuin Shell 历史同步服务的 server.toml 与 .env 配置，覆盖 0.0.0.0 暴露、open_registration、PostgreSQL sslmode 缺失/禁用、含 # 未转义密码、弱口令与明文传输等 10 项高危风险。

## 真实需求证据

自托管 Atuin 同步服务器存储开发者全量终端历史（常含凭据/内网拓扑），官方文档与社区运维 Issue 频繁出现公网误开 open_registration、数据库禁用 SSL 及 TOML 大小写键误配导致的安全暴露需求。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 1 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：应用 Reviewer-B（PASS_WITH_FIXES）全部修复：新增 _safe_urlparse 预转义密码中未编码 #、unquote 解码密码、parse_qs 严格解析 sslmode，以及大写 TOML 键自动识别与小写归一化；3/3 自测与对抗用例全部通过。

## 权威参照

- [Atuin Official Documentation: Self-Hosting Sync Server](https://docs.atuin.sh/self-hosting/server-setup/)
- [Atuin GitHub Repository (server.toml & Environment Config)](https://github.com/atuinsh/atuin)
- [PostgreSQL Documentation: libpq SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
