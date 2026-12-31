# V0–V3 迭代与对抗评审记录 — P07 (kavita-env-compose-jwt-authz-opds-security-auditor--g35y--p07)

## 1. 参照项目调研与差距分析
- https://github.com/advisories/ghsa-r6xw-vr9q-6g8x
- https://euvd.enisa.europa.eu/vulnerability/EUVD-2026-155523
- https://github.com/Kareadita/Kavita

- **差距分析**：针对 Kavita 四段版本号（0.9.1.4）与 ASP.NET Core 大小写不敏感 JSON 配置特性做专项解析，避免通用正则工具漏报小写 tokenKey。

## 2. 独立对抗评审覆盖
- **评审配置**：1 independent adversarial reviewer (R4 Security Red-Team)
- **视觉/界面验证**：`not_applicable_cli_auditor`

## 3. 评审缺陷与 V2 整改闭环
- R4 (Red-Team, P0): 实现大小写不敏感 TokenKey 解析、真实行号查找、强 TOKEN_KEY 环境变量覆盖消误报与浮动镜像标签检测。

## 4. V3 最终复验结论
- **实测结果**：Vulnerable sample: 4 findings (CVE-2026-110223, CVE-2026-150222, public 5000:5000, weak TokenKey); Hardened sample: 0 findings.
- **自动化测试**：`unittest` 全部通过（`tests_passed: true`）。
- **交付状态**：`V3` / `completed_local_pending_remote_push`（因沙箱无 GitHub PAT，随完整多分支归档交付）。
