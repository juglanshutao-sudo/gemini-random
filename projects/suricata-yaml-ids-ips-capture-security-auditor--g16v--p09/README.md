# Suricata suricata.yaml IDS/IPS 逃逸、权限降级与日志安全审计器

- **批次 / 槽位**: `20261230-g16v` / `P09`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

针对 Suricata IDS/IPS 引擎 YAML 配置的离线安全审计器，检测 HOME_NET 通配盲区、run-as root/UID 0 特权运行、stream.checksum-validation 关闭/async-oneside 开启/exception-policy: ignore 逃逸配置、核心应用层协议解析器关闭及 EVE JSON 告警日志失效，支持 SARIF 2.1.0。

## 核心机制

统一布尔值归一化覆盖 0/1/yes/no/true/false/disable，规范化去空格与列表解析 HOME_NET，全量检查 tls/http/http2/dns/quic/ssh/smb 解析器与 eve-log.types 含 alert 且非 /dev/null。

## V2–V3 实测结果与验收结论

全部红队绕过与加固单测通过（2/2 OK），全面封堵 '[ any ]'、user '0'/group root、数字 0 布尔值、async-oneside、http2 关闭及 /dev/null 空 eve-log 绕过。

## V2 独立对抗评审整改摘要

- 实现 _home_net_is_wildcard() 规范化列表、空白与 0.0.0.0/0、::/0，修复 '[ any ]' 绕过；统一 _is_true_like/_is_false_like 拦截数字 0 与 disable。
- 补齐已声明但未实现的 stream.async-oneside 与 exception-policy: ignore 检查，并将 run-as 扩展至 group: root 与 UID '0'。
- 扩展应用层解析器检查至 http2/quic/ssh/smb（兼容标量 tls: no），校验 eve-log 含 alert 类型且未指向 /dev/null。

## 真实需求证据

- https://github.com/advisories/GHSA-6v4p-4w5x-9fp2
- https://github.com/advisories/GHSA-4jpj-5857-48jp
- https://github.com/advisories/ghsa-4wwf-734g-mqm8
- https://github.com/advisories/GHSA-j33g-47h2-2687
- https://github.com/advisories/GHSA-7x36-v2p9-4w5j

## 参考项目与文献

- https://docs.suricata.io/en/latest/configuration/suricata-yaml.html
- https://docs.suricata.io/en/latest/security.html
- https://docs.suricata.io/en/suricata-7.0.14/upgrade.html
- https://docs.suricata.io/en/latest/output/eve/eve-json-output.html
