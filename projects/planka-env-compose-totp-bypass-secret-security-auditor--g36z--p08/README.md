# PLANKA 自托管部署离线安全审计器 (CVE-2026-105835 2FA TOTP 暴力绕过 / Secret / Proxy)

- **批次与槽位**：`20261231-g36z` / `P08`
- **类别**：`C`（探索研发：`False`，真实需求：`True`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/cli.py`

## 项目简介

针对 PLANKA 看板协作平台（CVE-2026-105835，2.2.0–2.2.1 2FA TOTP 暴力绕过），离线审计 docker-compose.yml 与 .env 中的镜像版本、SECRET_KEY 弱口令、TRUST_PROXY 与 OIDC/反代端口配置，支持 SARIF 2.1.0。

## 核心机制与 V2 整改亮点

V2 实现按服务隔离的环境变量与端口解析，消除 Caddy/Nginx 反代服务暴露 443:443 时误触发 `PLANKA-005`（TRUST_PROXY 误报）的缺陷，并修复 @sha256 摘要标签与预发布版本判定。

## 快速运行与复验

```bash
python3 src/cli.py --help
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://www.sentinelone.com/vulnerability-database/cve-2026-105835/
- https://github.com/plankanban/planka
- https://hub.docker.com/r/meltyshev/planka

**差距分析**：PLANKA 官方仓库与 Docker Hub 镜像未提供针对 CVE-2026-105835 窗口及反代 TRUST_PROXY / SECRET_KEY 误配的离线审计器。

## 真实需求证据

- https://www.sentinelone.com/vulnerability-database/cve-2026-105835/
- https://hub.docker.com/r/meltyshev/planka

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R4 Security Red-Team)
- **视觉检查**：`not_applicable_cli_auditor`
- **整改结论**：R4 指出多服务 Compose 中反代（Caddy 443:443）+ PLANKA TRUST_PROXY=true 触发误报及 @sha256 摘要绕过。V2 按服务作用域隔离端口与环境变量后全部消除并通过红队单测。
