# Bazarr `config.yaml` 字幕管理服务离线安全配置审计器

- **项目编号**：`bazarr-yaml-subtitle-sec-auditor--gem91n6--p06`（批次 `20270101-gem-91n6` · 槽位 `P06`）
- **分类**：`C` — 零依赖安全审计与运维工具（真实需求证据）
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

针对自托管字幕自动化服务 Bazarr 的离线配置安全审计 CLI，覆盖 7 项高频风险（监听地址暴露、鉴权关闭、弱口令、Sonarr/Radarr 明文通信与 TLS 校验、代理凭据泄露及弱 API Key），零第三方依赖。

## 快速运行

- 入口文件：`auditor.py`
- 运行方式：`python3 auditor.py`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：根据独立评审修复带引号值尾部行内 # 注释未被剥离的边界问题，并对 general.ip 增补方括号剥离与小写归一化以兼容 [::1]。

## 权威参照（References）

- [Bazarr Official Wiki — Authentication & Security Settings](https://wiki.bazarr.media/Getting-Started/Setup-Guide/)
- [TRaSH Guides — Servarr / Bazarr Security & Reverse Proxy Hardening](https://trash-guides.info/)
- [OWASP Configuration & Deployment Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Configuration_Cheat_Sheet.html)
