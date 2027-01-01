# Prosody XMPP (prosody.cfg.lua) 即时通讯服务器安全审计器

- **项目编号**：`prosody-cfg-xmpp-sec-auditor--gem103a9--p07`
- **所属批次**：`20270102-gem-103a9`（槽位 `P07`）
- **分类**：C（安全审计与实用工程工具）
- **入口文件**：`prosody_auditor.py`
- **迭代阶段**：V3（已完成）
- **独立评审数**：1
- **真实需求证据**：是（对应真实工程运维/安全审计痛点）

## 项目简介

面向 Prosody XMPP 服务器的离线 prosody.cfg.lua 安全配置审计器，检测关闭 c2s/s2s TLS 加密、关闭 s2s 证书认证、开放带内注册、明文口令存储（internal_plain）、废弃 SSL/TLS 协议、管理/HTTP 接口通配绑定及明文 admin_telnet 模块（PROSODY-001~011），真实需求对应自建联邦 XMPP 服务加密降级与未授权注册防护。

## V3 评审修复与复验

依据独立评审（Reviewer-B，MINOR）将 _strip_lua_comments 重写为支持任意等号层级 --[=[...]=] 长注释与引号转义的字符级状态机，支持多行 Lua 表接口通配检测，并排除 modules_disabled 块内的 admin_telnet 误报，全部测试通过。

## 权威参照（≥3）

- [Prosody IM Official Documentation — Security & TLS Configuration](https://prosody.im/doc/security)
- [Prosody IM Official Documentation — Authentication Providers](https://prosody.im/doc/authentication)
- [RFC 7590 — Use of Transport Layer Security (TLS) in XMPP](https://datatracker.ietf.org/doc/html/rfc7590)
