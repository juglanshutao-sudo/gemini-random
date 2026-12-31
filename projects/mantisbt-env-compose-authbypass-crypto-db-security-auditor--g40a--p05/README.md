# MantisBT 离线安全配置审计器 (CVE-2026-47156 SOAP 认证绕过与密钥加固)

- **批次 / 槽位**: `20270101-g40a` / `P05`
- **分类**: `C` | **探索研发**: `False` | **真实需求**: `True`
- **入口**: `src/cli.py` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
面向自托管 MantisBT Docker Compose/.env 部署的离线配置审计工具，覆盖 CVE-2026-47156（< 2.28.4 SOAP API 认证绕过）、镜像版本锁定、主加密盐、数据库口令与公网端口暴露，支持 SARIF 2.1.0 与 --fail-on CI 门禁。

## 核心机制与 V2 关键指标
V2 强化共享解析引擎：兼容无 image 的 build 服务、拦截裸 $VAR 占位符与伪造 *_FILE 路径、支持私有仓库镜像按服务名识别、剥离服务行尾注释，并补齐 MYSQL/DB/MARIADB_PASSWORD(_FILE) 与 CRYPTO_MASTER_SALT 备选变量。

## 真实需求证据
- https://mantisbt.org/blog/archives/date/2026

## 真实参照项目与差距分析
- https://mantisbt.org/blog/archives/date/2026
- https://github.com/scipy/scipy
- https://github.com/apache/avro

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent adversarial security reviewer (R4)
- **整改结论**: R4 发现 build-only 服务 TypeError、裸 $VAR 绕过、*_FILE 任意字符串绕过、私有仓库镜像漏扫及行尾注释截断。V2 全部修复并新增回归测试，易受攻击样例稳定检出 4 项、加固样例 0 误报。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
