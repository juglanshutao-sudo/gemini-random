# OpenProject 自托管部署离线安全审计器 (CVE-2026-52785 SQLi / Secret / HTTPS)

- **批次与槽位**：`20261231-g36z` / `P07`
- **类别**：`C`（探索研发：`False`，真实需求：`True`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/cli.py`

## 项目简介

针对 OpenProject 项目管理平台（CVE-2026-52785 <17.3.3 与 17.4.0 基线时间戳 SQL 注入），离线审计 docker-compose.yml 与 .env 中的版本、SECRET_KEY_BASE 熵值、HTTPS 开关与公网端口暴露，支持 SARIF 2.1.0 输出。

## 核心机制与 V2 整改亮点

V2 精确处理 17.4.1-rc.1 等预发布号仍受 CVE-2026-52785 影响、支持 @sha256 摘要固定镜像、非精确浮动标签（如 :17/:17-slim）、${VAR:-default} 弱密钥回退与多服务环境隔离。

## 快速运行与复验

```bash
python3 src/cli.py --help
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://www.sentinelone.com/vulnerability-database/cve-2026-52785/
- https://github.com/opf/openproject
- https://github.com/opf/openproject-docker-compose

**差距分析**：OpenProject 官方 docker-compose 模板侧重快速启动，未内置 CVE-2026-52785 版本区间核验、SECRET_KEY_BASE 弱密钥检测与 `OPENPROJECT_HTTPS=false` 下线前阻断。

## 真实需求证据

- https://www.sentinelone.com/vulnerability-database/cve-2026-52785/
- https://github.com/opf/openproject-docker-compose

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R4 Security Red-Team)
- **视觉检查**：`not_applicable_cli_auditor`
- **整改结论**：R4 指出 17.4.1-rc.1 预发布号被误判为安全、@sha256 摘要标签绕过以及 :17 浮动主版本标签漏报。V2 全部修复并补充红队单测通过。
