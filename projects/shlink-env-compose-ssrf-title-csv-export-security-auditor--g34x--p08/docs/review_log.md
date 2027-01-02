# P08 独立对抗评审与 V0–V3 迭代记录

- **项目**：Shlink 离线配置与 Compose SSRF/CSV 导出安全审计器 (CVE-2026-50887 / 18738) (`shlink-env-compose-ssrf-title-csv-export-security-auditor--g34x--p08`)
- **批次**：`20261231-g34x`
- **评审配置**：1 independent security red-team reviewer (R4)
- **视觉/静态核验**：`not_applicable_cli_auditor`

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/advisories/GHSA-p85r-x2wj-mxqj
- https://github.com/advisories/GHSA-ghrv-q878-w45x
- https://nvd.nist.gov/vuln/detail/CVE-2026-50887
- https://nvd.nist.gov/vuln/detail/CVE-2026-18738
- https://github.com/shlinkio/shlink

Shlink 部署依赖大量环境变量控制短链标题自动抓取与重定向安全，传统依赖扫描无法联立检测 AUTO_RESOLVE_TITLES 等 SSRF 放大开关与 CSV 导出脆弱版本。

## 2. 独立对抗评审发现与 V2 整改闭环
R4 建议为 CVE-2026-18738 建立独立规则 ID 并修复 Compose 内联环境、prerelease 比较与 SARIF 字段完整性。V2 全部落实并通过 4/4 单元测试。

## 3. V3 最终复验结论
- 单元测试：`PYTHONPATH=. python3 -m unittest discover -s tests` 全部通过。
- 核心结果：SSRF 开关与双 CVE 独立映射，输出标准 SARIF 2.1.0 与严格 CI 退出码。
- 环境限制说明：无 GitHub PAT 凭据（`completed_local_pending_remote_push`）；沙箱无头 Chromium 不可用（`blocked_by_sandbox_chromium_zygote`），所有探索图表均经真实 PNG 视觉检查。
