# Tor 中继配置（torrc）安全审计 CLI (`torrc-relay-sec-auditor--gem25f2--p05`)

- **批次**：`20261230-gem-25f2`（槽位 `P05`）
- **类别**：`C` — 开发者安全审计与工程工具
- **入口文件**：`torrc_auditor.py`
- **独立评审人数**：1 名
- **真实需求证据**：Tor Project 官方中继安全加固指南及常见公网暴露开放 SOCKS/ControlPort 导致中继被劫持与流量去匿名化的高频运维痛点。

## 简介
静态审计 Tor torrc 配置文件的 9 类高危风险：非回环 SocksPort/ControlPort 暴露、缺少 CookieAuthentication/HashedControlPassword、SafeLogging 0、宽泛 ExitPolicy accept *:*、缺少 User 降权与 Sandbox 0，支持 JSON 报告与 --self-test。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 1 名独立子智能体只读代码与方法学审查。
- **V3**：应用 V2 评审 #2 建议：防护空值 SocksPort 崩溃、检测无端口裸 IP 0.0.0.0、认证指令改用 last-wins 语义、TOR-008 升级为严格正则 ^16:[0-9A-Fa-f]{58}$。

## 参考资料
- [Tor Manual (torrc reference) — Tor Project](https://2019.www.torproject.org/docs/tor-manual.html.en)
- [Tor Relay Operations Guide — Community Portal](https://community.torproject.org/relay/)
- [Reduced Exit Policy — Tor Project](https://gitlab.torproject.org/legacy/trac/-/wikis/doc/ReducedExitPolicy)
