# MyBB Compose/.env 离线安全基线审计器 (CVE-2026-45122 / 47245)

- **批次与槽位**: `20261231-g39c` / `P08`
- **类别**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/cli.py`

## 项目概述
针对 MyBB 社区论坛自托管栈的离线安全审计器，覆盖低于 1.8.40 的认证绕过与安全缺陷（CVE-2026-45122 / CVE-2026-47245）、弱 MYBB_DB_PASS、Cookie Secure 标志与公网暴露，输出 SARIF 2.1.0。

## 核心实现与 V2 整改要点
V2 按 R4 评审将 MYBB-004 由失败开放黑名单改为严格白名单（仅允许 1/true/yes/on，拦截 disabled 或未解析占位符）、在 MYBB_DB_TYPE=sqlite 时消除 MYBB-003 误报，并加固 *_FILE 校验。

## 参考项目
- https://github.com/mybb/mybb
- https://nvd.nist.gov/vuln/detail/CVE-2026-45122
- https://www.sentinelone.com/vulnerability-database/cve-2026-47245/

## 真实需求证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-45122
- https://www.sentinelone.com/vulnerability-database/cve-2026-47245/
- https://github.com/mybb/mybb

## 评审与验证
- **评审覆盖**: 1 independent red-team reviewer (R4 Security Auditor)
- **视觉验证**: `not_applicable_cli_tool`
- **自动化测试**: `python3 -m unittest discover -s tests -p "test_*.py" -v`（全部通过）
