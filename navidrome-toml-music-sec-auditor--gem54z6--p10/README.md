# Navidrome 自托管音乐服务 navidrome.toml 安全审计器

- **项目编号**：`navidrome-toml-music-sec-auditor--gem54z6--p10`
- **所属批次**：`20261231-gem-54z6`（槽位 `P10`）
- **分类**：C · 真实需求驱动的工程安全审计与协议调试
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`audit_navidrome.py`

## 项目简介

针对 Navidrome navidrome.toml 的零依赖 Python 3.11+ tomllib 安全审计 CLI，检测反向代理认证头全网段信任（ReverseProxyWhitelist）、公开分享、明文 HTTP BaseURL、下载/转码滥用、弱会话超时与调试日志泄漏（self-test 6/0）。

## 验证与复测结果

- python3 audit_navidrome.py --self-test -> NAVIDROME SELF-TEST PASS: insecure=6, hardened=0。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：采纳独立评审员 B 意见：补齐 SessionTimeout 零值变体（0s/0m/0m0s）判定并为 TOML 解析/文件读取增加优雅异常处理（exit 2），复验 --self-test 通过（6/0）。

## 权威参照

- [Navidrome Official Docs — Configuration Options](https://www.navidrome.org/docs/usage/configuration-options/)
- [Navidrome GitHub Repository — Security & Reverse Proxy](https://github.com/navidrome/navidrome)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
