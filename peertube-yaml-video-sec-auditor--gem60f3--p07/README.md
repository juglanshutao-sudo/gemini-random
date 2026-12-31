# PeerTube 联邦自托管视频平台 production.yaml 安全配置审计器

- **项目编号**：`peertube-yaml-video-sec-auditor--gem60f3--p07`（20261231-gem-60f3 · P07）
- **所属类别**：C · 自托管基础设施与协议安全审计工具
- **入口文件**：`audit_peertube.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：已完成（V3）

## 项目简介

离线审计 PeerTube `production.yaml` 的 8 类关键安全配置：弱 `secrets.peertube`、关闭 `webserver.https`、宽泛 `trust_proxy`（`*`/`all`/`true`）、弱数据库口令、无审批开放注册、HTTP 视频导入内网 SSRF、关闭 `frameguard` 及 verbose 日志泄漏。

## 真实需求证据

PeerTube 管理员部署联邦视频节点时，若配置 `trust_proxy: ['*']`、未启用 HTTPS 或在 HTTP 视频导入中放行内网 IP，将直接引发 X-Forwarded-For 伪造、ActivityPub 签名失效与 SSRF 漏洞。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 B 评定 PASS_WITH_FIXES：指出第 60–67 行存在重复的 `frameguard` 分支而未真正检出 `PT-IMPORT-SSRF`，并建议支持 YAML 字符串布尔、将 `audit_config` 纳入 `try/except`、补充 `trust_proxy: all` 与 `trace/silly` 日志级别。
- **V3（修复复验）**：彻底重构规则 6–7 为独立的 `PT-IMPORT-SSRF`（检测 `allow_internal_ip`/`private_ip`）与 `PT-FRAMEGUARD-OFF`，新增 `_as_bool` 辅助函数、异常安全包装及 `all`/`trace`/`silly` 规则，8 项自测全部通过。

## 复验结果

运行 `python3 -W default audit_peertube.py --self-test` 通过：`PEERTUBE SELF-TEST PASS: insecure=8, hardened=0`。

## 权威参照（≥3）

- [PeerTube Official Documentation — Production Configuration & Hardening](https://docs.joinpeertube.org/admin/configuration)
- [PeerTube GitHub Repository — config/production.yaml.example](https://github.com/Chocobozzz/PeerTube)
- [OWASP Server-Side Request Forgery (SSRF) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
