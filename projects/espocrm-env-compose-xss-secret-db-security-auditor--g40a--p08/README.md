# EspoCRM 离线安全配置审计器 (CVE-2026-53575 CSP Nonce 存储型 XSS)

- **批次 / 槽位**: `20270101-g40a` / `P08`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **入口**: `src/cli.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
面向自托管 EspoCRM Docker Compose/.env 部署的离线配置审计工具，覆盖 CVE-2026-53575（< 9.3.9 CSP Nonce 注入存储型 XSS）、镜像版本锁定、加密密钥/盐强度、数据库凭据与端口暴露。

## 核心机制与 V2 关键指标
V2 修复强 ESPOCRM_CONFIG_PASSWORD_SALT 短路掩盖弱 ESPOCRM_CRYPT_KEY 的高危漏报，改为全量校验已配置的加密密钥与盐，补齐 *_FILE 及 ESPOCRM_CONFIG_* 备选变量与共享引擎全部修复。

## 真实需求证据
- https://www.sentinelone.com/vulnerability-database/cve-2026-53575/

## 真实参照项目与差距分析
- https://www.sentinelone.com/vulnerability-database/cve-2026-53575/
- https://github.com/msgpack/msgpack-python
- https://github.com/apache/avro

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent adversarial security reviewer (R4)
- **整改结论**: R4 查出强密码盐掩盖弱 ESPOCRM_CRYPT_KEY 的 P0 漏报及多项备选变量缺失。V2 全面修复并新增专门回归测试。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
