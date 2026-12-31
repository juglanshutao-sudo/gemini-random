# RomM 自托管复古游戏库 .env 安全配置审计器

- **项目 ID**：`romm-env-retro-library-sec-auditor--gem63j6--p10`
- **所属批次**：`20261231-gem-63j6`（槽位 `P10`）
- **类别**：C · 真实需求安全配置审计与协议调试器
- **入口文件**：`audit_romm.py`
- **独立评审人数**：1

## 项目简介

面向自托管复古游戏库 RomM 的离线 .env 安全配置审计 CLI，覆盖 9 类生产风险（ROM-001~009：弱 ROMM_AUTH_SECRET_KEY、弱 DB_PASSWD 与 DB_ROOT_PASSWD、远程 MariaDB 无 TLS、明文 ROMM_BASE_URL、OIDC 弱密钥与明文服务地址、外部 Redis 无密码、元数据 API 占位凭证）。V3 修复引号行内注释、大小写协议、畸形 URL 告警并移除 ROM-009 早停 break。

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：独立评审员 B 评 REQUEST_CHANGES：指出 parse_env 引号值后行内注释、URL 协议头大小写敏感、两处畸形 URL 被静默跳过，以及 ROM-009 循环内 break 导致多个占位元数据 API 密钥仅报告首个。
- **V3**：已修复全部 4 项问题并复验 --self-test（ROM-001~ROM-009 全检出，bad_score=0, good_score=100, PASS）。

## 参考资料

- [RomM Official Documentation — Environment Variables](https://docs.romm.app/latest/Getting-Started/Environment-Variables/)
- [RomM GitHub Repository — rommapp/romm](https://github.com/rommapp/romm)
- [OWASP Cheat Sheet Series — Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
