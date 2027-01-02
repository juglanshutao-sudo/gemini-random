# Matomo 自托管部署离线安全审计器 (CVE-2026-78850 SSRF / Trusted Hosts / TLS)

- **批次 / 槽位**: `20261231-g37a` / `P07`
- **类别**: `C`（探索研发：`False`，真实需求：`True`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `src/cli.py`

## 项目简介
针对 Matomo 自托管统计平台 CVE-2026-78850（<=5.11.2 SiteContentDetector/SitesManager SSRF），离线静态审计 Compose、.env 与 config.ini.php 中的版本基线、trusted_hosts 通配符、force_ssl 与数据库弱口令，输出 SARIF 2.1.0。

## 核心机制与 V2 整改亮点
V2 修复 semver_le 忽略预发布号导致 matomo:5.11.3-rc.1 绕过漏洞判定的关键缺陷，支持 compose.yaml、env_file、流式 YAML 与精确 .env 行号归因，同时校验 127.0.0.0/8 环回段防端口误报。

## 参照项目与差距分析
- https://nvd.nist.gov/vuln/detail/CVE-2026-78850
- https://www.sentinelone.com/vulnerability-database/cve-2026-78850/
- https://github.com/matomo-org/matomo

**差距分析**：Matomo 内置系统检查仅在实例运行后于 Web 后台可见；本工具可在上线前离线同时审计容器编排与 config.ini.php 安全基线并输出标准 SARIF。

## 真实需求证据
- https://nvd.nist.gov/vuln/detail/CVE-2026-78850
- https://www.sentinelone.com/vulnerability-database/cve-2026-78850/

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R4 Security Red-Team)
- **评审摘要**：R4 发现 matomo:5.11.3-rc.1 预发布镜像绕过 CVE-2026-78850 判定、compose.yaml 未识别及低熵密码绕过。V2 全部修复并通过红队回归测试。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
