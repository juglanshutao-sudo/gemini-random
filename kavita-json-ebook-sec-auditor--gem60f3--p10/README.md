# Kavita 自托管电子书/漫画服务器（appsettings.json / .env）安全审计器

- **项目编号**：`kavita-json-ebook-sec-auditor--gem60f3--p10`（20261231-gem-60f3 · P10）
- **所属类别**：C · 自托管基础设施与协议安全审计工具
- **入口文件**：`audit_kavita.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：已完成（V3）

## 项目简介

针对 Kavita 自托管阅读服务的 `appsettings.json` 与 `.env` 离线安全审计器，检出默认/弱 JWT `TokenKey`、全网段绑定 `0.0.0.0`、非回环明文 HTTP `HostName` 与 OPDS API Key 泄漏、OIDC 自动登录混用、Debug 日志与生产 Swagger 暴露。

## 真实需求证据

Kavita 默认 `appsettings.json` 若沿用模板 `TokenKey` 或在公网明文 HTTP 下开启 OPDS/Swagger，会导致 JWT 伪造、API Key 明文窃取与未授权接口探测。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 B 评定 FAIL（3 项阻塞问题）：(1) `Logging.LogLevel` 为字符串时触发 `AttributeError` 崩溃且忽略小写嵌套键；(2) `host.startswith('http://')` 区分大小写漏报 `HTTP://`；(3) `KAV-OPDS-HTTP` 对 `http://localhost:5000` 产生误报。
- **V3（修复复验）**：全面修复 3 项阻塞缺陷：新增大小写无关的 `_extract_log_level` 安全兼容字符串/嵌套字典结构、统一 `_is_non_loopback_http` 供 `KAV-HTTP-HOST` 与 `KAV-OPDS-HTTP` 复用、移除冗余空分支、将 `audit_config` 纳入异常保护，并新增回归测试全部通过。

## 复验结果

运行 `python3 -W default audit_kavita.py --self-test` 通过：`KAVITA SELF-TEST PASS: insecure=7, hardened=0, lower_log=1`。

## 权威参照（≥3）

- [Kavita Official Documentation — Configuration & Security (appsettings.json)](https://wiki.kavitareader.com/installation/)
- [Kavita GitHub Repository](https://github.com/Kareadita/Kavita)
- [OWASP JSON Web Token (JWT) Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html)
