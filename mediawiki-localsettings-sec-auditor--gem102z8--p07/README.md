# MediaWiki (LocalSettings.php) 企业知识库离线安全配置审计器

- **批次编号**：`20270102-gem-102z8`（`P07` / `gem102z8`）
- **项目目录**：`mediawiki-localsettings-sec-auditor--gem102z8--p07`
- **分类**：`C` — 真实需求安全审计与工程工具
- **入口文件**：`audit_mediawiki.py`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

纯 Python 离线 PHP 语句级静态审计器，具备注释剥离与引号感知分号语句切分器，支持多行数组（如跨行 $wgFileExtensions）与单行多语句解析，覆盖 11 类 MediaWiki 安全风险并内置注释陷阱防误报测试。

## 真实需求证据

真实企业与开源社区痛点：MediaWiki LocalSettings.php 中的 $wgEnableUploads 配合危险扩展名（php/phtml/svg）、$wgRawHtml=true 导致存储型 XSS、匿名编辑/建号未收紧、$wgShowExceptionDetails 泄露堆栈及弱 $wgSecretKey 是常见高危漏洞源。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：根据独立评审（Reviewer-B）以引号感知的 `;` 分隔 PHP 语句迭代器替换逐行正则，彻底修复跨行 $wgFileExtensions 数组与单行多语句漏报问题，并对 $wgGroupPermissions 权限名统一小写归一化。复验自测 PASS（insecure_findings=11, hardened_score=100, comment_trap=OK）。

## 运行与复验方式

```bash
python3 audit_mediawiki.py --self-test
```

## 权威参照（References）

- [MediaWiki Manual — Security for System Administrators](https://www.mediawiki.org/wiki/Manual:Security)
- [MediaWiki Manual — LocalSettings.php Configuration Settings](https://www.mediawiki.org/wiki/Manual:Configuration_settings)
- [OWASP Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
