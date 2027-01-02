# SuiteCRM 离线安全配置审计器 (CVE-2026-63213 路径穿越 / CVE-2026-63215 SQLi)

- **批次 / 槽位**: `20270101-g40a` / `P06`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **入口**: `src/cli.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
面向自托管 SuiteCRM 7.x/8.x Docker Compose/.env 部署的离线安全审计器，核验 CVE-2026-63213 与 CVE-2026-63215 双分支修复基线（7.15.2+ / 8.10.2+）、APP_SECRET、数据库凭据与端口暴露，支持 SARIF 2.1.0。

## 核心机制与 V2 关键指标
V2 同步加固共享解析引擎，补充 DB_PASSWORD_FILE / MARIADB_PASSWORD / SUITECRM_APP_SECRET 备选环境变量，并新增覆盖 6.5.29、7.15.1/7.15.2(-rc1)、8.10.1/8.10.2(-rc1) 的全分支版本边界回归测试。

## 真实需求证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-63213
- https://www.cve.org/CVERecord?id=CVE-2026-63215
- https://github.com/SuiteCRM/SuiteCRM/releases/tag/v7.15.2

## 真实参照项目与差距分析
- https://nvd.nist.gov/vuln/detail/CVE-2026-63213
- https://www.cve.org/CVERecord?id=CVE-2026-63215
- https://github.com/SuiteCRM/SuiteCRM/releases/tag/v7.15.2

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent adversarial security reviewer (R4)
- **整改结论**: R4 指出 build-only 崩溃、裸 $VAR 绕过、DB_PASSWORD_FILE 缺失及多分支版本测试覆盖不足。V2 全部修复并补全 7 组版本分支回归测试。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
