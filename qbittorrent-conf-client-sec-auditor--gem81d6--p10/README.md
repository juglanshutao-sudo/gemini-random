# qBittorrent.conf 客户端 WebUI 安全配置审计器

- **项目编号**：`qbittorrent-conf-client-sec-auditor--gem81d6--p10`
- **所属批次**：`20270101-gem-81d6`（槽位 `P10`，类别 `C`）
- **主入口**：`audit_qbittorrent.py`
- **独立评审数**：1
- **状态**：已完成

## 项目简介

零依赖 Python CLI 静态安全审计器，覆盖 8 条 qBittorrent.conf WebUI 安全规则（QBT-001~008），检测公网无 HTTPS 暴露、LocalHostAuth 绕过、AuthSubnetWhitelist 通配符 CIDR、关闭 CSRF/点击劫持/Host 头防 DNS 重绑定保护、弱/缺失 PBKDF2 哈希及公网暴露下启用 AutoRun 外部命令执行。

## 真实需求证据

NAS 与家庭服务器大量部署 qBittorrent-nox WebUI，若在公网/全网卡监听时关闭 HTTPS、禁用 HostHeaderValidation/CSRFProtection 或配合 AutoRun 执行外部命令，极易遭 DNS 重绑定或 SSRF 触发远程代码执行（RCE）。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-B 指出节名大小写敏感（[preferences]/[autorun] 漏检）、未剥离行尾 # 注释及 QBT-008 空地址判断不一致 → V3 统一节名小写、支持行尾注释剥离并对齐 addr 判定集合，自测与回归全过（hardened=100, insecure=0/8 findings）。

## 权威参考资料

- [qBittorrent Official Wiki — WebUI API & Configuration](https://github.com/qbittorrent/qBittorrent/wiki/WebUI-API-(qBittorrent-4.1))
- [OWASP Cross-Site Request Forgery & DNS Rebinding Defense](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
- [CWE-78 — OS Command Injection via External Program Execution](https://cwe.mitre.org/data/definitions/78.html)
