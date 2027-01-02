# Diun diun.yml 容器镜像更新通知器安全审计器

- **项目 ID**：`diun-yml-image-notifier-sec-auditor--gem107e4--p06`
- **批次 / 槽位**：`20270102-gem-107e4` / `P06`
- **类别**：`C`（实用工程安全审计与工具）
- **入口文件**：`diun_audit.py`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

面向 Diun `diun.yml` 的离线静态安全审计 CLI（11 条规则 DIUN-001~011 + YAML 语法守护），覆盖 Docker/Swarm/Podman 远程端点 TLS 校验、镜像仓库凭据与 Webhook/SMTP/Telegram/Slack 密钥泄露检测。

## 真实需求证据

Docker/Podman 运维部署 Diun 监控私有镜像仓库时，常见误配包括明文 `tcp://` Docker API 无 mTLS、`insecureTLS: true`、`regopts` 与 `notif` 硬编码密码/Webhook Token，导致容器宿主机与私有仓库凭据暴露。

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 1 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-A 修复：修复整数 header key `str(hk).lower()` 崩溃、拆分 `DIUN-001`/`DIUN-002` 独立触发、扩展 `http://` 远程 provider 检测与大小写折叠、收紧 `${ENV_VAR}` 严格正则防绕过、补齐 `cookie`/`x-api-token` 敏感头及 YAML 解析错误处理；自测全过（11/11 规则覆盖）。

## 权威参照（References）

- [Diun Official Documentation: Configuration](https://crazymax.dev/diun/config/)
- [Diun GitHub Repository (crazy-max/diun)](https://github.com/crazy-max/diun)
- [Docker Engine Security: Protect the Docker daemon socket](https://docs.docker.com/engine/security/protect-access/)
