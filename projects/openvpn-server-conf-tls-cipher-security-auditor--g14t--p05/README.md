# OpenVPN 服务端配置与 TLS/加密套件安全审计器

- **批次 / 槽位**: `20261230-g14t` / `P05`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

面向 OpenVPN 2.6+ 服务端/客户端配置的离线静态安全审计 CLI，自动识别 SWEET32/弱加密套件（BF-CBC、DES、3DES、RC2）、VORACLE 压缩启用、缺失 TLS 控制通道认证（tls-crypt/tls-auth）、弱 HMAC、duplicate-cn 与危险 script-security，支持文本、JSON 与 SARIF 2.1.0 门禁输出。

## 核心机制

采用引号感知的 `#`/`;` 行内注释剥离与 `--` 命令行前缀归一化，递归解包 `push "..."` 推送指令审计压缩与路由风险，精准区分 `tls-version-min 1.2` 以上安全配置与 `ncp-disable`/裸 `compress` 风险。

## V2–V3 实测结果与验收结论

全部 V2 单元测试与红队绕过用例 PASS：成功拦截 `--cipher BF-CBC`、裸 `compress`、`push "compress lzo"`、`ncp-disable`、行内 `#`/`;` 注释尾部参数及客户端缺失 `remote-cert-tls server`，SARIF 2.1.0 与 `--fail-on` 退出码校验通过。

## V2 独立对抗评审整改摘要

- 修复引号感知的行内 `#`/`;` 注释剥离与 `--` 指令前缀剥离，封堵 `--cipher BF-CBC` 与行尾注释绕过。
- 新增 `push "..."` 推送指令解包审计、裸 `compress` 启用检测、`ncp-disable` 检测与客户端 `remote-cert-tls server` 核查。
- 补齐标准 SARIF 2.1.0 输出格式、`--fail-on` 门禁阈值与缺失文件退出码 2 规范。

## 真实需求证据

- https://github.com/wfg/docker-openvpn-client/issues/94
- https://github.com/OpenVPN/openvpn/issues/530
- https://github.com/OpenVPN/openvpn/issues/899
- https://github.com/OpenVPN/openvpn/issues/1089
- https://github.com/OpenVPN/openvpn/issues/1210

## 参考项目与文献

- https://openvpn.net/community-docs/community-articles/openvpn-2-6-manual/
- https://community.openvpn.net/Pages/CipherNegotiation
- https://community.openvpn.net/Security%20Announcements/SWEET32
