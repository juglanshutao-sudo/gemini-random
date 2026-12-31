# P07 · Kanidm 身份认证服务端 (server.toml) 安全配置审计器

- **项目 ID**：`kanidm-server-toml-sec-auditor--gem71t5--p07`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：C · 真实需求安全配置审计、协议调试与工程工具
- **入口文件**：`audit_kanidm.py`
- **独立评审数**：1

## 项目简介

面向真实 Rust 开源身份认证平台 Kanidm 的 server.toml 静态安全审计器，基于标准库 tomllib 检查缺失 TLS、非 HTTPS 或无主机名 origin、全局 trust_x_forward_for 伪造风险、裸 IPv6/非回环无 TLS LDAP、trace/debug 日志泄露与 online_backup 策略完整性。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：独立评审员 B 评 PASS_WITH_FIXES：指出 _extract_host('::1') 会将裸 IPv6 误切为 ':'、origin='https://' 缺主机名漏报、未校检 online_backup 的 schedule/versions>=7 及 trust_x_forward_for 非布尔类型。
- **V3**：修正 _extract_host 仅在单冒号或方括号格式切分端口、校验 origin.hostname 非空、新增 online_backup 周期与保留版本校验及非布尔 trust_x_forward_for 告警；--self-test 100% 通过。

## 权威参照

- [Kanidm Book — Server Configuration (server.toml)](https://kanidm.github.io/kanidm/stable/server_configuration.html)
- [Kanidm GitHub Repository (kanidm/kanidm)](https://github.com/kanidm/kanidm)
- [W3C WebAuthn Level 2 — Origin & Secure Context Requirements](https://www.w3.org/TR/webauthn-2/)
