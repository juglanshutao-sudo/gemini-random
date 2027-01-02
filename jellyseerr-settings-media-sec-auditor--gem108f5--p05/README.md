# Jellyseerr settings.json 自托管媒体请求服务安全配置审计器

- **项目编号**：`jellyseerr-settings-media-sec-auditor--gem108f5--p05`
- **所属批次**：`20270102-gem-108f5`（P05 / 自托管与协议安全审计）
- **入口文件**：`audit_jellyseerr.py`
- **当前阶段**：`V3`（已完成 · 1 名独立评审）

## 项目简介

离线扫描 Jellyseerr settings.json 的安全配置审计 CLI（8 大规则 JS-001~JS-008），检测弱/默认 API Key、CSRF 禁用、trustProxy 误配、非 HTTPS 公网 applicationUrl、明文下游媒体服务器连接、未授权自动审批与邮件明文传输风险。

## 真实需求证据

自托管社区（r/selfhosted 与 Jellyseerr 官方安全配置文档）高频出现因开启 trustProxy 暴露公网、未启用 CSRF 保护、弱 API Key、明文 HTTP 连接 Radarr/Sonarr 及开放自动审批权限导致媒体库与下游下载器被滥用的真实配置风险。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：1 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用独立评审修复：在 main() 中增加文件读取与 JSON 解析异常捕获（返回退出码 2）并复验全部 12 条坏样本与 100 分好样本自测。

## 权威参照

- [Jellyseerr Official Documentation](https://docs.jellyseerr.dev/)
- [Jellyseerr GitHub Repository](https://github.com/Fallenbagel/jellyseerr)
- [OWASP Cheat Sheet Series: Cross-Site Request Forgery Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
