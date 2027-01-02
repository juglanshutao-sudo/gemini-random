# PeerTube 自托管部署离线安全审计器 (CVE-2026-73211 SQLi / CVE-2026-57167 XSS / Secret)

- **批次 / 槽位**: `20261231-g37a` / `P06`
- **类别**: `C`（探索研发：`False`，真实需求：`True`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 项目简介
针对 PeerTube 联邦视频平台 2026 年漏洞（CVE-2026-73211 <8.1.6 ActivityPub SQL 注入、CVE-2026-57167 <8.2.2 JSON-LD 存储型 XSS），离线审计 Compose 与环境变量中的镜像版本、PEERTUBE_SECRET 强度、明文 HTTP 及公网端口暴露，支持 SARIF 2.1.0 输出。

## 核心机制与 V2 整改亮点
V2 统一升级解析内核支持 compose.yaml/env_file/流式 YAML、${TAG} 镜像标签变量展开、预发布版本受影响判定、低熵与未解析 ${VAR} 密钥拦截、Postgres/Redis 边车服务隔离及 SARIF tool.driver.rules 元数据补全。

## 参照项目与差距分析
- https://nvd.nist.gov/vuln/detail/CVE-2026-73211
- https://www.sentinelone.com/vulnerability-database/cve-2026-57167/
- https://github.com/chocobozzz/peertube

**差距分析**：PeerTube 官方文档以手工核对为主，缺乏自动化检测联邦实例版本漏洞、PEERTUBE_SECRET 熵值与 Webserver TLS 配置的离线 CLI 工具；本工具可直接嵌入发布前检查。

## 真实需求证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-73211
- https://www.sentinelone.com/vulnerability-database/cve-2026-57167/

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R4 Security Red-Team)
- **评审摘要**：R4 发现 peertube-postgres 边车服务误报、env_file 未读取、预发布标签绕过与 SARIF 缺少 driver.rules。V2 全部修复并通过红队回归测试与 SARIF 2.1.0 实测验证。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
