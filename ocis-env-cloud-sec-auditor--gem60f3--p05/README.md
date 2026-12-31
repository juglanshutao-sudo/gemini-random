# ownCloud Infinite Scale (oCIS) 自托管云盘 .env 安全配置审计器

- **项目编号**：`ocis-env-cloud-sec-auditor--gem60f3--p05`（20261231-gem-60f3 · P05）
- **所属类别**：C · 自托管基础设施与协议安全审计工具
- **入口文件**：`audit_ocis.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：已完成（V3）

## 项目简介

针对 ownCloud Infinite Scale (oCIS) 自托管部署中高频出现的 OCIS_INSECURE=true、PROXY_TLS=false、明文 HTTP OCIS_URL、弱/空 IDM_ADMIN_PASSWORD、Basic Auth 与默认 Demo 用户暴露风险，提供零依赖离线 .env 审计与 JSON/CI 退出码输出。

## 真实需求证据

ownCloud 官方文档与社区讨论中频繁记录因 Docker Compose 示例保留 OCIS_INSECURE=true、IDM_CREATE_DEMO_USERS=true 或弱 IDM_ADMIN_PASSWORD 直接上线导致的证书校验绕过与默认账户接管隐患。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 B 评定 PASS_WITH_MINOR：7 条核心规则准确；建议增强 .env 键名大小写归一化、单引号字面反斜杠保留、yes/no/on/off 布尔解析以及显式空密码 IDM_ADMIN_PASSWORD="" 检出。
- **V3（修复复验）**：全部落地评审员 B 建议：新增大小写归一化、`_parse_bool` 扩展布尔解析、单引号反斜杠字面保留与显式空密码规则，回归自测 `insecure=7, hardened=0` 全部通过。

## 复验结果

运行 `python3 -W default audit_ocis.py --self-test` 通过：`OCIS SELF-TEST PASS: insecure=7, hardened=0`。

## 权威参照（≥3）

- [ownCloud Infinite Scale (oCIS) Official Documentation — Environment Variables & Security](https://doc.owncloud.com/ocis/next/deployment/services/env-vars-special-scope.html)
- [ownCloud oCIS GitHub Repository — Proxy & IDM Configuration](https://github.com/owncloud/ocis)
- [OWASP Cheat Sheet Series — Transport Layer Security & Secrets Management](https://cheatsheetseries.owasp.org/)
