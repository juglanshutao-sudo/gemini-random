# Owncast 自托管直播服务器 JSON/YAML 安全配置审计器

- **项目编号**：`owncast-yaml-stream-sec-auditor--gem61g4--p07`（批次 `20261231-gem-61g4` · 槽位 `P07`）
- **分类**：C · 自托管基础设施与协议安全审计工具
- **入口文件**：`owncast_auditor.py`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
- **真实需求证据**：Owncast 运维实践中常见保留默认推流密钥 `abc123`、在 `externalActions` 或 `customJavascript` 注入危险脚本、以及公开目录列表（YP）搭配弱密钥导致直播间劫持与存储型 XSS。

## 项目概述

离线审计自托管直播平台 Owncast 的 JSON/YAML 导出配置，覆盖 9 条规则：streamKey 与 adminPassword 独立强度检测、customJavascript XSS/供应链面、externalActions 中 `javascript:`/`data:`/`vbscript:` 与明文 HTTP 链接、ActivityPub 联邦 HTTPS 约束、S3 明文与密钥、公开聊天反垃圾与监听地址暴露。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 B 评定 PASS_WITH_FIXES（高优先）：发现 `parse_simple_yaml` 未将空字典 `{}` 转为列表导致 YAML 列表字典型 `externalActions` 被丢弃；建议同时独立审计 `streamKey` 与 `adminPassword`、扩展 `OWN-003` 检测 `data:`/`vbscript:`、忽略 `https://` 大小写并增加 CLI 解析异常处理。
- **V3**：重写 `parse_simple_yaml` 完整支持列表字典块解析，独立校验 `streamKey`/`adminPassword`，扩展 `OWN-003` 覆盖 `javascript:`/`data:`/`vbscript:` 并增加大小写不敏感与 CLI 异常处理；新增 YAML XSS 回归测试全部通过。

## 权威参考资料

- [Owncast Official Documentation — Security & Configuration](https://owncast.online/docs/configuration/)
- [Owncast GitHub Repository — Server Config & External Actions](https://github.com/owncast/owncast)
- [OWASP Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
