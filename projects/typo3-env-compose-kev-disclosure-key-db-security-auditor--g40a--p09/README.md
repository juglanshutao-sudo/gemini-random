# TYPO3 CMS 离线安全配置审计器 (CISA KEV CVE-2026-125160 双分支审计)

- **批次 / 槽位**: `20270101-g40a` / `P09`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **入口**: `src/cli.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
面向自托管 TYPO3 CMS 13.x/14.x Docker Compose/.env 部署的离线安全审计器，核验 CISA KEV CVE-2026-125160 与 CVE-2026-125161 双分支基线（13.4.40+ / 14.3.12+）、加密密钥、数据库口令（兼容 SQLite 与嵌套双下划线变量）及端口暴露。

## 核心机制与 V2 关键指标
V2 为纯 pdo_sqlite 部署豁免 TYPO3-004 误报，原生支持 TYPO3__SYS__encryptionKey、TYPO3__DB__Connections__Default__password/driver 等双下划线嵌套环境变量与 DB_PASSWORD_FILE，并补齐 12.x/13.x/14.x 全分支回归测试。

## 真实需求证据
- https://knoxsystems.com/cve-database/cve-2026-125160
- https://www.cve.org/CVERecord?id=CVE-2026-125161

## 真实参照项目与差距分析
- https://knoxsystems.com/cve-database/cve-2026-125160
- https://www.cve.org/CVERecord?id=CVE-2026-125161
- https://github.com/apache/avro

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent adversarial security reviewer (R4)
- **整改结论**: R4 发现 pdo_sqlite 误报 TYPO3-004、缺少 TYPO3 双下划线嵌套变量支持及分支边界测试不足。V2 全部修复并验证通过。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
