# P09 独立对抗评审与 V0–V3 迭代记录

- **项目**：Homebox 离线配置与 Compose OIDC 邮箱鉴权绕过审计器 (CVE-2026-144598) (`homebox-env-compose-oidc-email-auth-bypass-security-auditor--g34x--p09`)
- **批次**：`20261231-g34x`
- **评审配置**：1 independent security red-team reviewer (R4)
- **视觉/静态核验**：`not_applicable_cli_auditor`

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/advisories/GHSA-jf9c-vqg3-xp7v
- https://nvd.nist.gov/vuln/detail/CVE-2026-144598
- https://github.com/sysadminsmedia/homebox

Homebox 的 OIDC 配置常拆散在 .env 与 docker-compose.yml 两处，单文件正则检查极易漏报跨文件组合鉴权绕过风险。本工具在合并配置视图上执行组合策略审计。

## 2. 独立对抗评审发现与 V2 整改闭环
R4 指出跨文件 OIDC 组合检测缺失及 Compose 内联环境/YAML 注释/SARIF 元数据问题。V2 实现跨文件合并关联并全部通过 4/4 单元测试。

## 3. V3 最终复验结论
- 单元测试：`PYTHONPATH=. python3 -m unittest discover -s tests` 全部通过。
- 核心结果：跨 .env 与 docker-compose.yml 合并检测 OIDC 邮箱接管组合风险，精准覆盖 CVE-2026-144598。
- 环境限制说明：无 GitHub PAT 凭据（`completed_local_pending_remote_push`）；沙箱无头 Chromium 不可用（`blocked_by_sandbox_chromium_zygote`），所有探索图表均经真实 PNG 视觉检查。
