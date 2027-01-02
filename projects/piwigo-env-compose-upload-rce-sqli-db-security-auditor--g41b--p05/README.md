# Piwigo 离线安全配置审计器 (CVE-2026-42322 上传 RCE 与 CVE-2026-42323 SQLi)

- **批次与槽位**: `20270101-g41b` / `P05`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 1. 项目概述
面向自托管 Piwigo Docker Compose/.env 部署的离线配置安全审计工具，覆盖 CVE-2026-42322（< 16.4.0 任意文件上传 RCE）与 CVE-2026-42323/44642（SQLi）、容器 root/privileged 提权面、弱数据库口令、伴随 DB 端口暴露与调试开关，输出 SARIF 2.1.0。

## 2. 核心机制与 V2 实测结果
V2 全面加固共享解析与规则引擎：支持 compose.yaml/yml 优先级自动发现、带引号保护的行内 # 注释剥离、裸端口公网暴露识别、香农熵弱口令判定、词边界预发布正则（消除 16.4.0-source 误报）、--fail-on INFO 门禁、SARIF 2.1.0 driver.rules、伴随 MariaDB/MySQL 端口审计与 PGID=0/user=0/privileged 检查，并兼容 *_FILE Docker Secrets。

## 3. 参照项目与真实需求证据
### 参照项目
- https://nvd.nist.gov/vuln/detail/CVE-2026-42322
- https://www.ox.security/ox-radar/cve/CVE-2026-42323/
- https://www.rapid7.com/db/vulnerabilities/cve-2026-44642/

### 真实需求证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-42322
- https://www.ox.security/ox-radar/cve/CVE-2026-42323/
- https://www.rapid7.com/db/vulnerabilities/cve-2026-44642/

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent adversarial security reviewer (R4)
- **评审与整改摘要**: R4 发现行内注释误判、裸端口漏报、--fail-on INFO 失效、16.4.0-source 误判预发布、弱口令缺少香农熵、SARIF 缺少 driver.rules 及伴随 DB 服务漏扫。V2 全部修复并补齐边界单测，易受攻击样例检出 4 项、加固样例 0 误报。
- **视觉/静态验证**: `not_applicable_cli_tool`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
