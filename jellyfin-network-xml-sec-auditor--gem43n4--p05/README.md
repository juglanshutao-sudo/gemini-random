# Jellyfin network.xml 媒体服务器网络配置安全审计器

- **项目编号**：`jellyfin-network-xml-sec-auditor--gem43n4--p05`（Batch `20261231-gem-43n4` / `P05`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_jellyfin.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

面向自托管 Jellyfin 实例的 network.xml 离线安全审计 CLI，检测明文 HTTP 暴露、未启用 HTTPS、通配 KnownProxies、不安全远程访问、弱 PublishedServerUriBySubnet 通配网段等高危配置。

## 真实需求证据

自托管媒体服务器用户频繁因 Jellyfin network.xml 中误配 KnownProxies、EnableRemoteAccess 或 PublishedServerUriBySubnet 导致反向代理 IP 伪造或明文凭证暴露（参见 Jellyfin 官方 Networking 文档与社区安全排障高频问题）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 672 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 发现修复 JF-006：遍历 ./PublishedServerUriBySubnet/string 子元素并引入 ipaddress.ip_network 通配网段检测，补充回归测试且 --self-test 全通过。

## 权威参考（≥3）

- [Jellyfin Official Docs: Networking Configuration](https://jellyfin.org/docs/general/networking/)
- [Jellyfin Reverse Proxy & KnownProxies Security Guide](https://jellyfin.org/docs/general/networking/nginx/)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
