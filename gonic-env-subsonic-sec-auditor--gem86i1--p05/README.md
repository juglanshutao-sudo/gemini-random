# Gonic (Subsonic 音乐服务) `.env` 安全与部署审计器

- **项目编号**：`gonic-env-subsonic-sec-auditor--gem86i1--p05`（批次 `20270101-gem-86i1` / 槽位 `P05`）
- **分类**：C · 真实运维需求与离线安全审计工具
- **状态**：已完成（V3）｜独立评审数：1
- **入口文件**：`gonic_env_auditor.py`

## 简介
面向自托管 Subsonic 兼容音乐服务器 Gonic 的离线 `.env` 安全审计 CLI，检测公网明文监听、TLS 证书残缺、Jukebox 宿主机声卡暴露、SQLite 临时目录风险、敏感根目录挂载与弱密钥占位符。

## V0–V3 迭代摘要
- **V0**：与历史 1,360 项零重叠查重并完成 `lab/coordination` 登记。
- **V1**：核心代码落地与自动化自测/基准验证通过。
- **V2**：完成 1 名独立只读评审。
- **V3**：根据独立评审修复：支持行内 # 注释剥离与 export 空白兼容、改用 ipaddress 模块识别 IPv4/IPv6 非回环绑定、改用 posixpath.normpath 精确区分 /tmp 与 /tmpsafe、新增负扫描间隔告警。

## 权威参照（≥ 3 项）
- [Gonic Official GitHub Repository — Configuration Options](https://github.com/sentriz/gonic)
- [OpenSubsonic API Specification](https://opensubsonic.netlify.app/)
- [OWASP Configuration & Deployment Management Cheat Sheet](https://cheatsheetseries.owasp.org/)
