# 独立对抗评审与 V0–V3 迭代日志 (P06)

- **项目**: `peertube-env-compose-sqli-jsonld-xss-secret-security-auditor--g37a--p06`
- **批次**: `20261231-g37a`
- **评审覆盖**: 1 independent adversarial reviewer (R4 Security Red-Team)

## 1. 参照项目与差距分析（立项 V0）
- https://nvd.nist.gov/vuln/detail/CVE-2026-73211
- https://www.sentinelone.com/vulnerability-database/cve-2026-57167/
- https://github.com/chocobozzz/peertube

- **差距分析**: PeerTube 官方文档以手工核对为主，缺乏自动化检测联邦实例版本漏洞、PEERTUBE_SECRET 熵值与 Webserver TLS 配置的离线 CLI 工具；本工具可直接嵌入发布前检查。

## 2. 独立对抗评审发现与 V2 整改闭环
- **核心发现与修复**: R4 发现 peertube-postgres 边车服务误报、env_file 未读取、预发布标签绕过与 SARIF 缺少 driver.rules。V2 全部修复并通过红队回归测试与 SARIF 2.1.0 实测验证。
- **核心实现更新**: V2 统一升级解析内核支持 compose.yaml/env_file/流式 YAML、${TAG} 镜像标签变量展开、预发布版本受影响判定、低熵与未解析 ${VAR} 密钥拦截、Postgres/Redis 边车服务隔离及 SARIF tool.driver.rules 元数据补全。

## 3. V3 验收核验
- **单元测试**: `PASS`
- **视觉/运行核验**: `not_applicable_cli_auditor`
- **交付状态**: `completed_local_pending_remote_push`（受沙箱无 GitHub PAT 限制，完整多分支本地仓库已打包交付）
