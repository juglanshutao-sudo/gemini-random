# Transmission Daemon settings.json 离线 RPC 安全审计器

- **项目编号**：`transmission-settings-json-sec-auditor--gem82e7--p10`
- **所属批次**：`20270101-gem-82e7`（槽位 `P10`，类别 `C`）
- **入口文件**：`audit_transmission.py`
- **独立评审人数**：1
- **真实需求证据**：Transmission RPC 曾因默认缺乏 Host 白名单校验暴露 CVE-2018-5702 DNS Rebinding 远程命令执行风险，且大量 NAS/家庭服务器配置中存在明文密码与通配白名单。

## 简介

面向 Transmission BitTorrent 守护进程 settings.json 的离线安全审计工具（10 条规则 TRNS-001~010），核查 RPC 鉴权关闭、全网卡监听、IP 白名单通配符、DNS Rebinding（CVE-2018-5702 类）主机白名单防护、RPC 密码加盐哈希格式、加密传输、下载后脚本执行及不安全 umask。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-B 检出 TRNS-005 未拦截通配 rpc-host-whitelist、TRNS-007 仅校验 '{' 前缀易被伪造、缺少非法 JSON 与布尔类型防护 → V3 已升级为正则校验 Transmission 加盐 SHA-1 格式（{[0-9a-fA-F]{40}.{8,}）、拦截通配 host-whitelist、捕获 JSONDecodeError 并排除 bool 误判，对抗单测全通过。

## 参考资料

- [Transmission Official Documentation — Editing Configuration Files](https://github.com/transmission/transmission/blob/main/docs/Editing-Configuration-Files.md)
- [Project Zero / CVE-2018-5702 — Transmission DNS Rebinding Advisory](https://nvd.nist.gov/vuln/detail/CVE-2018-5702)
- [Transmission GitHub Repository](https://github.com/transmission/transmission)
