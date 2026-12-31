# Pi-hole v6 (pihole.toml) DNS 与管理面离线安全审计器

- **项目 ID**：`pihole-toml-dns-sec-auditor--gem73v7--p07`
- **批次 / 槽位**：`20261231-gem-73v7` / `P07`
- **分类**：C · 自托管配置与协议离线安全审计工具
- **入口文件**：`audit_pihole.py`
- **独立评审人数**：1 名

## 项目简介与实测结果

基于 Python 标准库 tomllib 的 Pi-hole v6 pihole.toml 离线安全审计器，覆盖开放解析器（ALL）、DNSSEC、rateLimit<=0、bogusPriv、混合端口标志解析（任意顺序 's'/'r' 识别）、空/缺失 API pwhash、app_sudo 与长会话超时等 10 条规则。

## 真实需求证据

Pi-hole v6 迁移至统一 pihole.toml 配置后，运维人员在配置 listeningMode='ALL'（开放 DNS 放大风险）、混合监听端口（如 443s,80o 明文管理面）与关闭 rateLimit 时极易引入高危暴露面。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 443so 端口标志顺序误报、443s,80o 混合明文端口漏报、负数 rateLimit.count 未检出以及 [webserver.api] 缺失 pwhash 键时未告警。
- **V3**：改用正则提取每端口尾部标志字母集合，同时检测无 TLS 与非重定向明文端口，升级 rateLimit.count <= 0 与缺失/空 pwhash 告警，自测与 V3 边界用例全部通过（insecure=10, secure=0, v3_edge=PASS）。

## 权威参照（≥ 3 项）

- [Pi-hole v6 Documentation — FTL Configuration (pihole.toml)](https://docs.pi-hole.net/ftldns/configfile/)
- [Pi-hole Docs — Webserver Port Syntax & TLS](https://docs.pi-hole.net/core/pihole-command/)
- [CISA / US-CERT Alert TA13-088A — DNS Amplification Attacks](https://www.cisa.gov/news-events/alerts/2013/03/29/dns-amplification-attacks)
