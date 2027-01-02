# Lidarr config.xml 自托管音乐管理服务安全配置审计器

- **项目编号**：`lidarr-config-music-sec-auditor--gem108f5--p10`
- **所属批次**：`20270102-gem-108f5`（P10 / 自托管与协议安全审计）
- **入口文件**：`audit_lidarr.py`
- **当前阶段**：`V3`（已完成 · 1 名独立评审）

## 项目简介

离线扫描 Lidarr config.xml 的安全配置审计 CLI（规则 LID-001~LID-008），核查 AuthenticationMethod、AuthenticationRequired、BindAddress 暴露、SSL 启用、API Key 强度、Trace/Debug 日志与遥测上报。

## 真实需求证据

Servarr 生态（Lidarr）自托管用户常在 config.xml 中遗留 AuthenticationMethod=None、BindAddress=* 暴露公网、未启用 SSL、AnalyticsEnabled 或 Trace 日志泄露 API Key，导致音乐库和下载客户端被外部操控。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：1 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用独立评审修复：在 main() 中增加 OSError、UnicodeDecodeError 与 ET.ParseError 异常捕获（返回退出码 2）并复验自测通过。

## 权威参照

- [Servarr Wiki: Lidarr Settings & Authentication](https://wiki.servarr.com/lidarr/settings)
- [Lidarr GitHub Repository](https://github.com/Lidarr/Lidarr)
- [OWASP XML Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/XML_Security_Cheat_Sheet.html)
