# V0–V3 迭代与对抗评审记录 — P05 (komga-env-compose-kosync-authz-cors-security-auditor--g35y--p05)

## 1. 参照项目调研与差距分析
- https://www.cve.org/CVERecord?id=CVE-2026-151098
- https://github.com/gotson/komga
- https://github.com/dokuwiki/dokuwiki/releases/tag/release-2026-07-14c

- **差距分析**：相较通用镜像扫描器仅报 OS 包漏洞，本审计器直击 Komga 业务层 CVE-2026-151098 版本阈值、application.yml CORS 策略与 remember-me 密钥熵值。

## 2. 独立对抗评审覆盖
- **评审配置**：1 independent adversarial reviewer (R4 Security Red-Team)
- **视觉/界面验证**：`not_applicable_cli_auditor`

## 3. 评审缺陷与 V2 整改闭环
- R4 (Red-Team, P0/P1): 补充 Compose 长语法端口检测、YAML 列表 CORS 通配符识别及 KOMGA-005 低熵/弱密钥检测，修复 -ls 后缀误判预发布版本。

## 4. V3 最终复验结论
- **实测结果**：Vulnerable sample: 6 findings (CRITICAL/HIGH/MEDIUM), exit code 2 on --fail-on high; Hardened sample: 0 findings, valid SARIF 2.1.0.
- **自动化测试**：`unittest` 全部通过（`tests_passed: true`）。
- **交付状态**：`V3` / `completed_local_pending_remote_push`（因沙箱无 GitHub PAT，随完整多分支归档交付）。
