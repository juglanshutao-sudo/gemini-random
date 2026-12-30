# Keepalived keepalived.conf VRRP 认证、脚本权限与组播暴露安全审计器

- **批次 / 槽位**: `20261230-g17w` / `P05`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

离线静态审计 Keepalived 配置文件，精准检测缺少 global_defs 作用域 enable_script_security、root/0:0 特权 script_user、位于 /tmp 等全局可写目录的 VRRP/notify 脚本、弱 VRRP PASS 口令、缺少 unicast_peer 的组播暴露以及缺失 vrrp_strict，支持 Text/JSON/SARIF 2.1.0 输出。

## 核心机制

采用花括号深度配对的块级解析器与引号感知注释剥离，严格限定 enable_script_security 必须位于 global_defs 块内，防止同名 vrrp_script 绕过或嵌套 virtual_ipaddress 块截断误报。

## V2–V3 实测结果与验收结论

全部红队绕过与加固配置单测通过（2/2 OK），精准拦截 vrrp_script enable_script_security 混淆、带引号 script_user "root" / user 0:0、/tmp 脚本路径及弱口令，并对含嵌套 virtual_ipaddress 块的加固配置零误报。

## V2 独立对抗评审整改摘要

- 修复 global_defs 作用域绕过：禁止将 vrrp_script 名称或注释中的 enable_script_security 误判为已开启全局脚本安全。
- 补齐带引号 root 与 UID 0 / 0:0 提权检查、全局可写目录（/tmp, /var/tmp, /dev/shm）脚本路径检查（KEEPALIVED-SCRIPT-003）。
- 重写花括号配对块提取器，消除 vrrp_instance 内嵌套块截断导致的 unicast_peer 误报。

## 公开可核验真实需求证据

- https://github.com/acassen/keepalived/issues/2617
- https://github.com/acassen/keepalived/issues/2689
- https://github.com/acassen/keepalived/issues/2634

## 参考项目与文献

- https://www.keepalived.org/documentation/keepalived-conf/
- https://www.keepalived.org/documentation/user-guide/configuration-synopsis/
- https://github.com/acassen/keepalived/blob/master/doc/man/man5/keepalived.conf.5.in
