# Debian/Ubuntu APT 软件源（sources.list & DEB822）供应链安全审计器

- **项目编号**: `apt-sources-repo-supplychain-auditor--gem30e7--p07`
- **所属批次**: `20261230-gem-30e7` (`P07`)
- **类别**: `C` — 真实工程安全与策略合规离线审计工具
- **入口文件**: `apt_sources_auditor.py`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `是`

## 简介

面向 Debian/Ubuntu 生产镜像与 CI 供应链安全需求，同时解析传统单行 sources.list 与现代 DEB822 .sources 文件，审计 [trusted=yes]、[allow-insecure=yes]、明文 http/ftp 传输、缺失 signed-by 钉扎及废弃全局 /etc/apt/trusted.gpg(.d) 密钥环风险。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #2 发现 MINOR（userinfo 绕过 http://127.0.0.1@evil.com/、IPv6 回环解析与 trusted.gpg.d 漏检）：V3 已改用 urlparse+ipaddress 严格主机名校验并纳入 trusted.gpg.d 与真值布尔变体，4/4 自测通过。

## 权威参考资料

- [sources.list(5) — Debian Manual Page (One-Line & DEB822)](https://manpages.debian.org/bookworm/apt/sources.list.5.en.html)
- [Debian Wiki: SecureApt & Signed-By Keyring Best Practices](https://wiki.debian.org/DebianRepository/UseThirdParty)
- [Ubuntu Security: APT Repository Key Management](https://ubuntu.com/server/docs/package-management)
