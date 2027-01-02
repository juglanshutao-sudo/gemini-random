# V0–V3 迭代与对抗评审记录 — P06 (hedgedoc-env-compose-proto-pollution-perm-security-auditor--g35y--p06)

## 1. 参照项目调研与差距分析
- https://nvd.nist.gov/vuln/detail/CVE-2026-102927
- https://github.com/advisories/GHSA-3fw4-j296-8xff
- https://github.com/hedgedoc/hedgedoc

- **差距分析**：将 HedgeDoc 双 2026 高危 CVE 版本基线与 CMD_SESSION_SECRET、CMD_ALLOW_ANONYMOUS、CMD_PROTOCOL_USESSL 等专属安全开关统一纳入离线 SARIF 流水线。

## 2. 独立对抗评审覆盖
- **评审配置**：1 independent adversarial reviewer (R4 Security Red-Team)
- **视觉/界面验证**：`not_applicable_cli_auditor`

## 3. 评审缺陷与 V2 整改闭环
- R4 (Red-Team, P0/P2): 新增浮动镜像标签告警与 Compose 长语法 published/host_ip 解析，修正 LinuxServer -ls 版本后缀解析。

## 4. V3 最终复验结论
- **实测结果**：Vulnerable sample: 6 findings (CVE-2026-102927, CVE-2026-134794, weak CMD_SESSION_SECRET, anonymous write, HTTP); Hardened sample: 0 findings.
- **自动化测试**：`unittest` 全部通过（`tests_passed: true`）。
- **交付状态**：`V3` / `completed_local_pending_remote_push`（因沙箱无 GitHub PAT，随完整多分支归档交付）。
