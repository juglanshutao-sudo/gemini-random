# osTicket 多分支离线安全配置审计器 (CVE-2026-18363 密码重置绕过与 HTTPS 加固)

- **批次与槽位**: `20270101-g41b` / `P09`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 1. 项目概述
面向自托管 osTicket 1.17.x/1.18.x Docker Compose/.env 部署的离线配置审计工具，覆盖 CVE-2026-18363（< 1.17.8 / < 1.18.4 密码重置令牌绕过）与 CVE-2026-145763、INSTALL_SECRET、FORCE_HTTPS、明文 HTTP OSTICKET_URL 与伴随 DB 暴露。

## 2. 核心机制与 V2 实测结果
V2 升级共享解析引擎，补齐 FORCE_HTTPS=false 高危检查、非回环 http:// OSTICKET_URL 检查、伴随数据库端口/弱口令审计、SARIF 2.1.0 driver.rules 以及 1.17.7/1.17.8、1.18.3/1.18.4、1.17.8-rc1 多分支边界单测。

## 3. 参照项目与真实需求证据
### 参照项目
- https://www.ox.security/ox-radar/cve/CVE-2026-18363/
- https://nvd.nist.gov/vuln/detail/CVE-2026-145763
- https://github.com/apache/avro

### 真实需求证据
- https://www.ox.security/ox-radar/cve/CVE-2026-18363/
- https://nvd.nist.gov/vuln/detail/CVE-2026-145763

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent adversarial security reviewer (R4)
- **评审与整改摘要**: R4 发现共享解析器缺陷、缺少 FORCE_HTTPS/HTTP URL 检查、缺少伴随 DB 审计及双分支边界单测。V2 全部修复并验证通过。
- **视觉/静态验证**: `not_applicable_cli_tool`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
