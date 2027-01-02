# 独立对抗评审与 V0–V3 迭代日志 (P07)

- **项目**: `matomo-env-compose-ssrf-trusted-hosts-tls-security-auditor--g37a--p07`
- **批次**: `20261231-g37a`
- **评审覆盖**: 1 independent adversarial reviewer (R4 Security Red-Team)

## 1. 参照项目与差距分析（立项 V0）
- https://nvd.nist.gov/vuln/detail/CVE-2026-78850
- https://www.sentinelone.com/vulnerability-database/cve-2026-78850/
- https://github.com/matomo-org/matomo

- **差距分析**: Matomo 内置系统检查仅在实例运行后于 Web 后台可见；本工具可在上线前离线同时审计容器编排与 config.ini.php 安全基线并输出标准 SARIF。

## 2. 独立对抗评审发现与 V2 整改闭环
- **核心发现与修复**: R4 发现 matomo:5.11.3-rc.1 预发布镜像绕过 CVE-2026-78850 判定、compose.yaml 未识别及低熵密码绕过。V2 全部修复并通过红队回归测试。
- **核心实现更新**: V2 修复 semver_le 忽略预发布号导致 matomo:5.11.3-rc.1 绕过漏洞判定的关键缺陷，支持 compose.yaml、env_file、流式 YAML 与精确 .env 行号归因，同时校验 127.0.0.0/8 环回段防端口误报。

## 3. V3 验收核验
- **单元测试**: `PASS`
- **视觉/运行核验**: `not_applicable_cli_auditor`
- **交付状态**: `completed_local_pending_remote_push`（受沙箱无 GitHub PAT 限制，完整多分支本地仓库已打包交付）
