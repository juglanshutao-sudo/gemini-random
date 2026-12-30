# strongSwan ipsec.conf 安全审计 CLI (`strongswan-ipsec-conf-sec-auditor--gem25f2--p06`)

- **批次**：`20261230-gem-25f2`（槽位 `P06`）
- **类别**：`C` — 开发者安全审计与工程工具
- **入口文件**：`ipsec_auditor.py`
- **独立评审人数**：1 名
- **真实需求证据**：企业 VPN 网关迁移至 RFC 7296 IKEv2 时频繁遗留 IKEv1/3DES/SHA1/modp1024 与非严格提议回退漏洞的真实合规审计需求。

## 简介
静态审计 strongSwan ipsec.conf 的 8 类密码学与协议隐患：弃用 IKEv1、Aggressive Mode、DES/3DES/MD5/SHA1/弱 DH 组、缺少严格后缀 !、PSK 认证及缺失 dpdaction，支持 %default 继承与 --self-test。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 1 名独立子智能体只读代码与方法学审查。
- **V3**：修复 V2 评审 #2 指出的 MAJOR 正则漏报：支持逗号后空格分隔的多提议列表，并补全 leftauth2/rightauth2 预共享密钥检测。

## 参考资料
- [strongSwan Security Recommendations](https://docs.strongswan.org/docs/latest/config/IKEv2CipherSuites.html)
- [RFC 7296: Internet Key Exchange Protocol Version 2 (IKEv2)](https://datatracker.ietf.org/doc/html/rfc7296)
- [RFC 8247: Algorithm Implementation Requirements for IKEv2](https://datatracker.ietf.org/doc/html/rfc8247)
