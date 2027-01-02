# Samba smb.conf 协议与共享权限安全加固审计器

- **批次 / 槽位**: `20261230-g14t` / `P08`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

静态审计 Samba `smb.conf` 配置的协议降级与共享越权风险，自动识别 SMB1/NT1 降级、NTLMv1 放行、未强制 SMB 签名、`map to guest = Bad User`、`null passwords`、明文密码降级、`wide links` 符号链接逃逸及可写匿名共享。

## 核心机制

实现反斜杠多行续行合并、Samba 全形态布尔值归一化（`yes/no/true/false/1/0/on/off`）以及 `[global]` 到各共享节的参数继承求值（如全局 `guest ok = yes` 继承至未显式覆盖的共享），支持 SARIF 2.1.0 输出。

## V2–V3 实测结果与验收结论

全部 V2 单元测试与红队用例 PASS：成功识别 `[global]` 继承导致的隐式匿名可写共享、`1`/`0`/`on`/`off` 布尔绕过、反斜杠续行隐藏的 `wide links`、`null passwords = yes` 与 `encrypt passwords = no`。

## V2 独立对抗评审整改摘要

- 实现 `[global]` 到各共享节的配置继承解析与反斜杠多行续行合并，消除全局开关下沉导致的共享漏报。
- 扩展 Samba 布尔归一化覆盖 `1`/`0`/`on`/`off`，并新增 `null passwords`、`encrypt passwords = no` 与 `unix extensions = no` + `wide links = yes` 组合检测。
- 补齐 SARIF 2.1.0 报告生成与 `--fail-on` 门禁退出码。

## 真实需求证据

- https://github.com/openwrt/packages/issues/25605
- https://github.com/ServerContainers/samba/issues/152
- https://github.com/dperson/samba/issues/465
- https://github.com/fortra/impacket/issues/2277
- https://github.com/brickbots/PiFinder/issues/687

## 参考项目与文献

- https://www.samba.org/samba/docs/current/man-html/smb.conf.5.html
- https://wiki.samba.org/index.php/Hardening_Samba_as_an_AD_DC
- https://wiki.samba.org/index.php/Samba_Security_Documentation
