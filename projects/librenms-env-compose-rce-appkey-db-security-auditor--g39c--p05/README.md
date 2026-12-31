# LibreNMS Compose/.env 离线安全基线审计器 (CVE-2026-86426)

- **批次与槽位**: `20261231-g39c` / `P05`
- **类别**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/cli.py`

## 项目概述
针对 LibreNMS 自托管部署的离线静态安全审计工具，检测低于 26.8.0 的未认证 RCE（CVE-2026-86426）、非 32 字节 base64 APP_KEY、弱 DB_PASSWORD、浮动标签与公网端口暴露，支持 JSON 与 SARIF 2.1.0 输出及 CI --fail-on 门禁。

## 核心实现与 V2 整改要点
V2 根据 R4 红队对抗评审修复 *_FILE 未解析占位符或 /dev/null 绕过、嵌入型 ${VAR} 占位符漏报、非 base64: 字符串绕过 LNMS-003、自定义镜像名被辅助词误过滤及 @sha256 摘要固定误报，新增对应自动化回归测试。

## 参考项目
- https://github.com/librenms/librenms
- https://www.astelia.io/post/cve-2026-86426
- https://community.librenms.org/t/where-to-find-git-clone-https-github-com-librenms-librenms-git-to-download/21000

## 真实需求证据
- https://www.astelia.io/post/cve-2026-86426
- https://github.com/librenms/librenms

## 评审与验证
- **评审覆盖**: 1 independent red-team reviewer (R4 Security Auditor)
- **视觉验证**: `not_applicable_cli_tool`
- **自动化测试**: `python3 -m unittest discover -s tests -p "test_*.py" -v`（全部通过）
