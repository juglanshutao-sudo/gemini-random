# Chrony chrony.conf NTP 放大攻击、NTS 认证与控制端口安全审计器

- **批次 / 槽位**: `20261230-g16v` / `P08`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

静态安全审计 Chrony NTP 配置文件，使用 ipaddress 网段语义识别宽泛或公网 allow 放大面、非回环 cmdallow/bindcmdaddress 远程控制风险、未启用 NTS（RFC 8915）的明文上游节点与 nocerttimecheck 禁用证书校验，支持 Text/JSON/SARIF 2.1.0。

## 核心机制

基于 ipaddress.ip_network 判断回环网段（正确放行 127.0.0.1/32 与 ::1/128）与公网/超宽前缀（检出 0.0.0.0/1 拆分通配绕过），行内注释保留 % 以兼容 IPv6 Zone ID，并逐条核查 server/pool/peer 的 nts 认证。

## V2–V3 实测结果与验收结论

全部红队绕过与回环误报回归测试通过（2/2 OK），精准拦截 0.0.0.0/1、bindcmdaddress 10.0.0.5、混合明文 pool 与 nocerttimecheck 1，同时对 127.0.0.1/32 与 ::1/128 零误报。

## V2 独立对抗评审整改摘要

- 改用 ipaddress.ip_network 检测前缀长度 <=4 或非私有公网 allow，封堵 0.0.0.0/1 + 128.0.0.0/1 拆分绕过；仅放行回环与 Unix Socket 的 bindcmdaddress。
- 用 net.is_loopback 消除 cmdallow 127.0.0.1/32 与 ::1/128 的 CRITICAL 误报，并感知 cmdport 0 禁用控制端口场景。
- 改为逐条检查 server/pool/peer 的 nts 标记并新增 nocerttimecheck 1 检测；% 仅在行首视为注释以保护 IPv6 Zone ID。

## 真实需求证据

- https://github.com/advisories/GHSA-86x8-8236-jh9x
- https://github.com/bottlerocket-os/bottlerocket/issues/4473
- https://github.com/advisories/GHSA-73h7-c2xm-9mrv

## 参考项目与文献

- https://chrony-project.org/doc/4.6.1/chrony.conf.html
- https://chrony-project.org/doc/4.6/chronyc.html
- https://chrony-project.org/doc/4.4/chronyc.html
- https://chrony-project.org/faq.html
- https://chrony-project.org/doc/spec/nts-compliant-128gcm.html
