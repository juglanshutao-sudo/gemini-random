# Flarum (config.php) 论坛配置离线安全审计器

- **项目编号**：`flarum-config-forum-sec-auditor--gem97u3--p06`
- **所属批次**：`20270101-gem-97u3`（槽位 `P06`，分类 `C` · 真实生态配置与协议离线安全审计工具）
- **入口文件**：`auditor.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：`V3 已完成`

## 核心摘要

面向真实 PHP 论坛系统 Flarum config.php 的离线安全审计工具，检测 FL-001~FL-008（生产 debug 开启、非 HTTPS 站点 URL、root 数据库账号、弱密码、远端 DB 缺少 PDO SSL、poweredByHeader 指纹暴露、弱 Referrer-Policy 与 strict=false）。

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 1 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应独立评审（B）：新增 PHP 注释剥离器（保留字符串内字符）与嵌套括号平衡扫描器避免 'options' => [...] 截断 database 块；FL-002 改用 urlparse 精确主机校验；FL-004 豁免 sqlite 与 getenv/$_ENV；FL-005 要求非空 options 数组；自测全通过（高危 0 分/8 项，加固 100 分/0 项）。

## 权威参照（≥ 3 项）

- [Flarum Official Documentation — Installation & config.php](https://docs.flarum.org/install/)
- [Flarum Security Policy & Hardening Guidelines](https://docs.flarum.org/security/)
- [OWASP HTTP Security Response Headers Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html)
