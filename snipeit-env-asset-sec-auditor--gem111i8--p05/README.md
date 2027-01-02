# Snipe-IT (.env) IT 资产管理系统离线安全配置审计器 CLI

- **项目 ID**: `snipeit-env-asset-sec-auditor--gem111i8--p05`
- **所属批次**: `20270102-gem-111i8`（槽位 `P05`，类别 `C · 离线安全审计与配置调试工具`）
- **入口文件**: `audit_snipeit.py`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

零依赖纯 Python 离线审计工具，针对 Snipe-IT .env 配置文件执行 10 项安全规则核查（APP_DEBUG、APP_KEY 熵值/base64 规范、APP_URL HTTPS、COOKIE_SECURE、MAIL_HOST/TLS、DB 弱口令与备份加密等），输出结构化 JSON 评分与修复建议。

## 真实需求证据

Snipe-IT 为企业级开源 IT 资产管理标杆系统（GitHub 11k+ Stars），运维部署中频繁出现 APP_DEBUG=true 泄漏环境变量、弱 APP_KEY、HTTP 明文回传、未启用 SESSION_SECURE_COOKIE 与 SAML/LDAP 明文凭据等高危误配（CVE-2023/2024 系列配置风险）。

## 运行与自测

```bash
python3 audit_snipeit.py --self-test
```

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（B）给出 MINOR_FIX：指出 MAIL_HOST 配置为方括号 IPv6 回环 [::1] 时需先剥离方括号再判定本地地址。
- **V3**: 在 MAIL_HOST 判定中剥离 [] 方括号并复跑 --self-test（secure_score=100, insecure_findings=10, edge_findings=1, PASS）。

## 权威参照（≥ 3 条）

- [Snipe-IT Official Documentation — Configuration (.env Security Settings)](https://snipe-it.readme.io/docs/configuration)
- [Snipe-IT GitHub Repository — Security Policy & Advisories](https://github.com/snipe/snipe-it/security)
- [OWASP Configuration Management & Laravel Hardening Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Laravel_Cheat_Sheet.html)
