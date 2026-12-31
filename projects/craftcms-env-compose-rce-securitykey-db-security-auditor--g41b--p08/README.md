# Craft CMS 离线安全配置审计器 (CVE-2026-56382 Yii2 RCE 与 32 位安全密钥加固)

- **批次与槽位**: `20270101-g41b` / `P08`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 1. 项目概述
面向自托管 Craft CMS Docker Compose/.env 部署的离线配置审计工具，覆盖 CVE-2026-56382（5.5.0–5.9.13 Yii2 事件处理器注入 RCE，5.9.14 修复）、32 字符以上 CRAFT_SECURITY_KEY、生产环境 ALLOW_ADMIN_CHANGES/DEV_MODE 与伴随 DB 暴露。

## 2. 核心机制与 V2 实测结果
V2 收窄服务匹配关键词为 ('craftcms','craft-cms','craftcms/cms') 消除 minecraft 等含 craft 子串服务误报，将 CRAFT_SECURITY_KEY 最小长度提升至 32 字符，新增 CRAFT_ALLOW_ADMIN_CHANGES 与 CRAFT_DEV_MODE 生产加固规则及伴随 DB 审计。

## 3. 参照项目与真实需求证据
### 参照项目
- https://nvd.nist.gov/vuln/detail/CVE-2026-56382
- https://www.sentinelone.com/vulnerability-database/cve-2026-56382/
- https://github.com/apache/avro

### 真实需求证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-56382
- https://www.sentinelone.com/vulnerability-database/cve-2026-56382/

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent adversarial security reviewer (R4)
- **评审与整改摘要**: R4 发现过宽关键词 'craft' 误命中 minecraft 服务、CRAFT_SECURITY_KEY 12 字符阈值偏低及缺少生产变更/开发模式检查。V2 全部修复并补齐回归测试。
- **视觉/静态验证**: `not_applicable_cli_tool`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
