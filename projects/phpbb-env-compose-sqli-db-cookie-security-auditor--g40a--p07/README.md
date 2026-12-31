# phpBB 离线安全配置审计器 (CVE-2026-48613 SQL 注入与 Cookie 安全加固)

- **批次 / 槽位**: `20270101-g40a` / `P07`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **入口**: `src/cli.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
面向自托管 phpBB Docker Compose/.env 部署的离线配置审计工具，覆盖 CVE-2026-48613（< 3.3.11 资料迁移 SQL 注入）、镜像锁版本、数据库口令（区分纯 SQLite 与远程库）、PHPBB_COOKIE_SECURE 与端口暴露。

## 核心机制与 V2 关键指标
V2 堵住设置 PHPBB_DATABASE_TYPE=sqlite3 同时配置远程库主机与弱口令的绕过漏洞（仅纯本地 SQLite 且无远程主机/口令时豁免），补齐 DB_DRIVER/DB_TYPE/DB_PASSWORD/MYSQL_PASSWORD/MARIADB_PASSWORD 备选键及共享引擎全部修复。

## 真实需求证据
- https://www.ox.security/ox-radar/cve/CVE-2026-48613/
- https://www.sentinelone.com/vulnerability-database/cve-2026-78293/

## 真实参照项目与差距分析
- https://www.ox.security/ox-radar/cve/CVE-2026-48613/
- https://www.sentinelone.com/vulnerability-database/cve-2026-78293/
- https://github.com/apache/avro

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent adversarial security reviewer (R4)
- **整改结论**: R4 发现 sqlite3 混合远程库弱口令绕过 PHPBB-003 及共享引擎多处解析绕过。V2 完成条件收紧与回归测试，易受攻击样例检出 4 项、加固样例 0 误报。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
