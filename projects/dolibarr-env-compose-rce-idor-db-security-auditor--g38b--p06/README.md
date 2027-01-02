# Dolibarr 部署配置离线安全审计器 (CVE-2026-37711 RCE / CVE-2026-149065 IDOR)

- **批次 / 槽位**: `20261231-g38b` / `P06`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 简介
面向自托管 Dolibarr ERP/CRM Docker Compose 与 .env 的离线安全审计工具，覆盖 CVE-2026-37711（RCE，22.0.0–22.0.4 与 24.0.0-alpha）及 CVE-2026-149065（IDOR，<=23.0.4 与 24.x <24.0.2）、弱 DB/管理员凭据与公网暴露，支持 SARIF 2.1.0 与 --fail-on。

## 核心机制与 V2 整改实测
V2 同步升级共享解析引擎（引号列表、旁路过滤、预发布后缀、连续弱口令、*_FILE 支持）并修正 DOLI-002 修复建议与版本判定口径一致，通过红队回归测试与 vulnerable/hardened CLI 退出码复验。

## 参照项目与差距分析
- https://github.com/dolibarr/dolibarr
- https://www.sentinelone.com/vulnerability-database/cve-2026-37711/
- https://www.cve.org/CVERecord?id=CVE-2026-149065

**差距分析**: Dolibarr 上游仓库未提供离线 Compose/.env 安全审计与 CVE-2026-37711/149065 版本门禁；本工具以零依赖 Python CLI 填补部署前自动化核验空白。

## 真实需求证据
- https://www.sentinelone.com/vulnerability-database/cve-2026-37711/
- https://www.cve.org/CVERecord?id=CVE-2026-149065
- https://nvd.nist.gov/vuln/detail/CVE-2026-156848

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R4 Red-Team Security)
- **视觉检查**: `not_applicable_cli_tool`
- **结论**: R4 指出 DOLI-002 修复建议与版本阈值不一致及共享引擎的引号/预发布/顺序弱口令逃逸问题。V2 全部修复并补充回归单测与 SARIF 验证。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
