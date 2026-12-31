# Kimai Compose/.env 离线安全基线审计器 (CVE-2026-80198)

- **批次与槽位**: `20261231-g39c` / `P06`
- **类别**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/cli.py`

## 项目概述
针对 Kimai 工时系统的离线安全配置审计器，核查低于 2.56.0 的 Twig 模板密钥泄露（CVE-2026-80198, CVSS 8.7）、弱 APP_SECRET、DATABASE_URL 空/弱/URL编码密码与公网暴露，支持 SARIF 2.1.0 与 CI 门禁。

## 核心实现与 V2 整改要点
V2 修复 R4 发现的 DATABASE_URL 空密码（mysql://kimai:@db）与省去密码（mysql://kimai@db）正则绕过、增加 urllib.parse.unquote 解码后熵校验（同时保留 sqlite:// 零误报），并加固 *_FILE 与迭代变量解析。

## 参考项目
- https://github.com/kimai/kimai
- https://www.sentinelone.com/vulnerability-database/cve-2026-80198/
- https://github.com/librenms/librenms

## 真实需求证据
- https://www.sentinelone.com/vulnerability-database/cve-2026-80198/
- https://github.com/kimai/kimai

## 评审与验证
- **评审覆盖**: 1 independent red-team reviewer (R4 Security Auditor)
- **视觉验证**: `not_applicable_cli_tool`
- **自动化测试**: `python3 -m unittest discover -s tests -p "test_*.py" -v`（全部通过）
