# LimeSurvey 离线安全配置审计器 (CVE-2026-146651 存储型 XSS 与密钥加固)

- **批次与槽位**: `20270101-g41b` / `P06`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 1. 项目概述
面向自托管 LimeSurvey Docker Compose/.env 部署的离线配置审计工具，覆盖 CVE-2026-146651（7.11.0–7.15.0 存储型 XSS，7.15.1 修复）、管理员与数据库弱口令、调试开关、明文 HTTP PUBLIC_URL 与伴随 DB 暴露。

## 2. 核心机制与 V2 实测结果
V2 同步升级共享解析引擎并补充 LIMESURVEY_ADMIN_PASS / LIMESURVEY_DB_PASSWORD 别名、DEBUG/LIMESURVEY_DEBUG/YII_DEBUG 检查、非回环 http:// PUBLIC_URL/BASE_URL 检查、伴随数据库端口/弱口令审计与 SARIF 2.1.0 driver.rules。

## 3. 参照项目与真实需求证据
### 参照项目
- https://www.cve.org/CVERecord?id=CVE-2026-146651
- https://fluidattacks.com/advisories/clementine
- https://github.com/apache/avro

### 真实需求证据
- https://www.cve.org/CVERecord?id=CVE-2026-146651
- https://fluidattacks.com/advisories/clementine

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent adversarial security reviewer (R4)
- **评审与整改摘要**: R4 指出共享解析器缺陷、缺少调试模式与明文 HTTP URL 规则、缺少伴随 DB 审计及边界单测。V2 全部修复并验证 7.15.1-rc1 拦截与 SARIF 2.1.0 合规。
- **视觉/静态验证**: `not_applicable_cli_tool`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
