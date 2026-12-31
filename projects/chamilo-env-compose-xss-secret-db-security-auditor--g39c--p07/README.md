# Chamilo LMS Compose/.env 离线安全基线审计器 (CVE-2026-54747)

- **批次与槽位**: `20261231-g39c` / `P07`
- **类别**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/cli.py`

## 项目概述
针对 Chamilo LMS 开源教学平台的离线配置审计器，核查低于 2.0.3 的存储型 XSS（CVE-2026-54747）、弱 APP_SECRET、APP_DEBUG/APP_ENV 非生产模式、DATABASE_URL/DB_PASSWORD 弱凭据与公网暴露，输出 SARIF 2.1.0。

## 核心实现与 V2 整改要点
V2 修复 R4 指出的三大缺口：在 CHAM-004 补充 APP_ENV=dev/test 检查、将 resolve_var_ref 升级为 6 跳迭代变量解析拦截 ${A}→${B}→1 间接配置，并新增 CHAM-005 数据库凭据强度审计规则。

## 参考项目
- https://github.com/chamilo/chamilo-lms
- https://www.cve.org/CVERecord?id=CVE-2026-54747
- https://github.com/kimai/kimai

## 真实需求证据
- https://www.cve.org/CVERecord?id=CVE-2026-54747
- https://github.com/chamilo/chamilo-lms

## 评审与验证
- **评审覆盖**: 1 independent red-team reviewer (R4 Security Auditor)
- **视觉验证**: `not_applicable_cli_tool`
- **自动化测试**: `python3 -m unittest discover -s tests -p "test_*.py" -v`（全部通过）
