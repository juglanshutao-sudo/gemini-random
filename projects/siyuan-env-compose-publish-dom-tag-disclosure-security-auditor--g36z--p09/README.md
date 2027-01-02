# SiYuan 思源笔记自托管部署离线安全审计器 (CVE-2026-68587 / CVE-2026-147624)

- **批次与槽位**：`20261231-g36z` / `P09`
- **类别**：`C`（探索研发：`False`，真实需求：`True`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`src/cli.py`

## 项目简介

针对 SiYuan 思源笔记自托管部署（CVE-2026-68587 <3.7.3 未认证 DOM 泄露与 CVE-2026-147624 3.7.4-alpha.2 至 <3.8.12 已发布标签推断），离线审计 docker-compose.yml 与 .env 中的镜像版本、accessAuthCode、servePath 与端口暴露。

## 核心机制与 V2 整改亮点

V2 补齐 `v3.7.3` 版本段分类与 `3.8.12-alpha.1` 预发布号判定，修复 YAML 块列表/流列表形式 `command:` 绕过 `SY-004`（空/弱 `--accessAuthCode` 检测）以及 `@sha256` 摘要标签绕过。

## 快速运行与复验

```bash
python3 src/cli.py --help
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://www.cve.org/CVERecord?id=CVE-2026-147624
- https://www.sentinelone.com/vulnerability-database/cve-2026-68587/
- https://github.com/siyuan-note/siyuan

**差距分析**：思源笔记自托管用户广泛使用 Docker Compose 暴露 Web 服务，但缺少同时覆盖 CVE-2026-68587/147624 双版本窗口与 CLI `--accessAuthCode` 强度的离线配置审计器。

## 真实需求证据

- https://www.cve.org/CVERecord?id=CVE-2026-147624
- https://www.sentinelone.com/vulnerability-database/cve-2026-68587/

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R4 Security Red-Team)
- **视觉检查**：`not_applicable_cli_auditor`
- **整改结论**：R4 指出 YAML 列表形式 command 绕过 SY-004、3.8.12-alpha.1 预发布误判、v3.7.3 版本空隙及 @sha256 摘要绕过。V2 全部修复并补充红队回归测试通过。
