# Gotify 通知服务 config.yml 安全审计器

- **项目编号**：`gotify-yml-notif-server-sec-auditor--gem54z6--p07`
- **所属批次**：`20261231-gem-54z6`（槽位 `P07`）
- **分类**：C · 真实需求驱动的工程安全审计与协议调试
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`audit_gotify.py`

## 项目简介

针对自托管 Gotify config.yml 的离线安全审计 CLI，覆盖默认弱管理员口令（admin）、明文 HTTP 暴露、宽松 CORS 正则通配、开放注册、数据库明文密码及 sslmode=disable/tls=false 与弱密码哈希强度（self-test 7/0）。

## 验证与复测结果

- python3 audit_gotify.py --self-test -> GOTIFY SELF-TEST PASS: insecure=7, hardened=0。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：采纳独立评审员 B 意见：修复 alloworigins 为字符串时逐字符迭代的边界缺陷、扩充宽泛 CORS 正则通配符集（.+、^.*$、https?://.*）、新增 MySQL tls=false 检测及 YAML 异常处理，复验 --self-test 通过（7/0）。

## 权威参照

- [Gotify Official Docs — Server Configuration](https://gotify.net/docs/config)
- [Gotify Server GitHub Repository](https://github.com/gotify/server)
- [OWASP Password Storage & CORS Security Guidelines](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
