# Moodle 部署配置离线安全审计器 (CVE-2026-26045 / CVE-2026-102580 / CVE-2026-102583)

- **批次 / 槽位**: `20261231-g38b` / `P05`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 简介
面向自托管 Moodle Docker Compose 与 .env 部署的零依赖离线安全审计 CLI，自动识别 CVE-2026-26045（备份恢复 RCE，修复版本 5.1.2 / 5.0.5 / 4.5.9）、弱数据库/管理员凭据与公网端口暴露，支持 JSON 与 SARIF 2.1.0 CI 门禁输出。

## 核心机制与 V2 整改实测
V2 响应 R4 红队审计，修复带引号 YAML 列表项 - "KEY=VAL" 解析、区分应用镜像 myorg/moodle-nginx 与旁路 exporter/db 容器、扩展 -a1/-snapshot 预发布版本匹配、增加连续弱口令（如 1234567890abcdef）检测并支持 Docker Secrets *_FILE 免误报。

## 参照项目与差距分析
- https://github.com/moodle/moodle
- https://moodle.org/mod/forum/discuss.php?d=473314
- https://nvd.nist.gov/vuln/detail/CVE-2026-102580

**差距分析**: 官方 Moodle 镜像与安全公告仅提供版本说明，缺少部署前离线校验 Compose/.env 版本分支、口令熵与端口绑定的 SARIF CI 工具；本审计器零依赖直接落地 CI 门禁。

## 真实需求证据
- https://moodle.org/mod/forum/discuss.php?d=473314
- https://nvd.nist.gov/vuln/detail/CVE-2026-102580
- https://www.sentinelone.com/vulnerability-database/cve-2026-102580/
- https://www.sentinelone.com/vulnerability-database/cve-2026-102583/

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R4 Red-Team Security)
- **视觉检查**: `not_applicable_cli_tool`
- **结论**: R4 发现引号环境变量列表项键值损坏、sidecar 子串过滤误杀 moodle-nginx、预发布后缀 -a1 漏报、顺序弱口令逃逸与 *_FILE 误报。V2 全部修复并新增红队回归单测与 SARIF 2.1.0 CLI 复验。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
