# Joomla 多分支离线安全配置审计器 (CVE-2026-133347 文件缓存 PHP 对象注入)

- **批次与槽位**: `20270101-g41b` / `P07`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **阶段与状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 1. 项目概述
面向自托管 Joomla 5.x/6.x Docker Compose/.env 部署的离线配置审计工具，覆盖 CVE-2026-133347（文件缓存 PHP 对象注入，5.4.12 与 6.2.2 双分支修复）、JOOMLA_CACHE_HANDLER=file 风险、JOOMLA_SECRET 与 DB 凭据及伴随 DB 暴露。

## 2. 核心机制与 V2 实测结果
V2 锚定镜像标签语义版本提取并拦截 php8.2-apache 等纯运行时标签绕过，补齐 JOOMLA_CACHE_HANDLER=file 高危规则、JOOMLA_DEBUG 检查、双分支边界测试（5.4.11/5.4.12、6.2.1/6.2.2、5.4.12-rc1）与伴随 DB 端口审计。

## 3. 参照项目与真实需求证据
### 参照项目
- https://accuweb.cloud/blog/joomla-vulnerability-security-update/
- https://developer.joomla.org/security-centre.html
- https://github.com/apache/avro

### 真实需求证据
- https://accuweb.cloud/blog/joomla-vulnerability-security-update/
- https://developer.joomla.org/security-centre.html

## 4. 独立对抗评审与验收记录
- **评审覆盖**: 1 independent adversarial security reviewer (R4)
- **评审与整改摘要**: R4 发现 joomla:php8.2-apache 被误解析为 8.2.0 造成漏报、缺少 JOOMLA_CACHE_HANDLER=file 与伴随 DB 检查及多分支边界单测。V2 全部修复并验证通过。
- **视觉/静态验证**: `not_applicable_cli_tool`
- **自动化测试**: `tests_passed = true`（详见 `docs/review_log.md`）
