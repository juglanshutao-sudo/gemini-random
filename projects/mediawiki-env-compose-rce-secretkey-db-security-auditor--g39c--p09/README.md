# MediaWiki Compose/.env 多分支安全基线审计器 (CVE-2026-151292)

- **批次与槽位**: `20261231-g39c` / `P09`
- **类别**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/cli.py`

## 项目概述
针对 MediaWiki 多维护分支的离线安全基线审计器，精确核查 CVE-2026-151292（CVSS 8.7，修复于 1.43.14 / 1.45.9 / 1.46.5 / 1.47.1）及关联 CVE-2026-151275/151263、弱 MW_SECRET_KEY、数据库密码与公网绑定。

## 核心实现与 V2 整改要点
V2 按 R4 评审修复 is_target_service 误过滤自定义镜像（如 myorg/mediawiki-db-patch:1.46.4）的 P0 绕过、消除 MEDIAWIKI_DB_TYPE=sqlite 误报与 @sha256 摘要固定误报，并加固 *_FILE 与变量递归解析。

## 参考项目
- https://github.com/wikimedia/mediawiki
- https://ethiack.com/info-hub/research/cve-2026-151292
- https://www.cve.org/CVERecord?id=CVE-2026-151275
- https://nvd.nist.gov/vuln/detail/CVE-2026-151263

## 真实需求证据
- https://ethiack.com/info-hub/research/cve-2026-151292
- https://www.cve.org/CVERecord?id=CVE-2026-151275
- https://nvd.nist.gov/vuln/detail/CVE-2026-151263

## 评审与验证
- **评审覆盖**: 1 independent red-team reviewer (R4 Security Auditor)
- **视觉验证**: `not_applicable_cli_tool`
- **自动化测试**: `python3 -m unittest discover -s tests -p "test_*.py" -v`（全部通过）
