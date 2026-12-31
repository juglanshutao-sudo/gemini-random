# Firefly III 自托管个人财务 .env 安全配置审计器

- **项目编号**：`firefly-iii-env-finance-sec-auditor--gem61g4--p05`（批次 `20261231-gem-61g4` · 槽位 `P05`）
- **分类**：C · 自托管基础设施与协议安全审计工具
- **入口文件**：`firefly_auditor.py`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
- **真实需求证据**：Firefly III 官方文档与 GitHub Issues/Discussions 中频繁出现因 Docker Compose 示例遗留默认 `SomeRandomStringOf32CharsExactly` 的 APP_KEY、`TRUSTED_PROXIES=*` 或 `remote_user_guard` 未锁代理导致财务数据加密失效或认证头伪造的真实运维事故。

## 项目概述

针对自托管个人财务系统 Firefly III 的 `.env` 配置，离线检测 10 项高危配置（APP_DEBUG、APP_KEY 32 字节/base64 强度、TRUSTED_PROXIES=*、明文 APP_URL、COOKIE_SECURE 缺失/关闭、弱 DB_PASSWORD、弱 STATIC_CRON_TOKEN、ALLOW_WEBHOOKS SSRF 面、remote_user_guard 伪造风险、外部地图坐标泄露）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 B 评定 PASS_WITH_FIXES：建议 `FF3-002` 对 `base64:` 前缀真正解码并校验 32 字节长度与字节多样性、`FF3-005` 在 HTTPS 下缺省 `COOKIE_SECURE` 时告警、`FF3-009` 在 `remote_user_guard` 搭配通配/空 `TRUSTED_PROXIES` 时告警，并增加 CLI 文件读写异常处理。
- **V3**：完整实现 `base64:` 32 字节解码校验、HTTPS 下缺省 `COOKIE_SECURE` 检出、`remote_user_guard` 代理约束检查与 CLI `OSError/UnicodeDecodeError` 优雅退出；自测与新增回归用例全部通过。

## 权威参考资料

- [Firefly III Official Documentation — Environment Variables (.env)](https://docs.firefly-iii.org/how-to/firefly-iii/installation/docker/)
- [Firefly III GitHub Repository — .env.example Security Settings](https://github.com/firefly-iii/firefly-iii/blob/main/.env.example)
- [OWASP Cheat Sheet Series — Session Management & Cryptographic Storage](https://cheatsheetseries.owasp.org/)
