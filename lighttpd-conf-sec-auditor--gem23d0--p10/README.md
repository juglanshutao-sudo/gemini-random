# Lighttpd lighttpd.conf Web 服务器安全离线审计 CLI (`P10`)

- **批次**：`20261230-gem-23d0` · **类别**：`C` (离线安全配置审计 CLI) · **入口**：`lighttpd_auditor.py`
- **独立评审数**：1 · **状态**：已完成 (`V3`)
- **需求证据**：针对真实运维/安全工程高频配置失误与已知 CVE/CWE 风险（已通过离线对抗用例验证）。

## 简介

离线审计 lighttpd.conf，支持块感知 TLS 检测（含 $SERVER["socket"]）、多块 MinProtocol 弱协议扫描（SSLv2–TLSv1.1）、目录列表、root 运行、server.tag 泄露、安全响应头缺失与 mod_status 暴露。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：独立评审 #2 发现 2 项 MAJOR（全局正则将 $SERVER["socket"]==":443" 启用 TLS 误报为 LGT-001；MinProtocol 仅检查首次匹配）及 MINOR（SSLv2 与无斜杠 lighttpd 标签漏检）。
- **V3 修复与复验**：V3 改为块感知 TLS 启用判断、使用 re.finditer 扫描全部 MinProtocol 块并补齐 SSLv2 与 lighttpd 标签检测，对抗自测全通过。

## 权威参照

- [Lighttpd Official Documentation — Mod_openssl & TLS Hardening](https://redmine.lighttpd.net/projects/lighttpd/wiki/Docs_SSL)
- [OWASP HTTP Security Response Headers Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html)
- [Mozilla SSL Configuration Generator (Lighttpd)](https://ssl-config.mozilla.org/)
