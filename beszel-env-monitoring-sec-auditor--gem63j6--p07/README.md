# Beszel 轻量主机监控 Hub/Agent .env 安全审计器

- **项目 ID**：`beszel-env-monitoring-sec-auditor--gem63j6--p07`
- **所属批次**：`20261231-gem-63j6`（槽位 `P07`）
- **类别**：C · 真实需求安全配置审计与协议调试器
- **入口文件**：`audit_beszel.py`
- **独立评审人数**：1

## 项目简介

面向 Beszel 监控 Hub 与 Agent 的离线 .env 安全配置审计器，覆盖 9 类规则（BSZ-001~009：缺失/弱 SSH 公钥与过时 ssh-rsa/ssh-dss、低熵 TOKEN、明文 HUB_URL/APP_URL、AUTO_LOGIN 旁路认证、开放 USER_CREATION、通配或裸端口 LISTEN 绑定、调试日志）。V3 补齐裸端口 LISTEN 检测、引号行内注释、畸形 URL 显式告警与 ssh-rsa 回归测试。

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：独立评审员 B 评 REQUEST_CHANGES：指出 parse_env 引号值后行内注释、BSZ-008 未捕获 Beszel 支持的裸端口形式（如 LISTEN=45876）、URL 协议大小写敏感、畸形 URL 静默跳过，以及自测未验证 ssh-rsa 触发 BSZ-002。
- **V3**：已全部修复 5 项评审意见并在 --self-test 新增 ssh-rsa + 裸端口 LISTEN=45876 回归断言，复验 PASS。

## 参考资料

- [Beszel Official Documentation — Environment Variables](https://beszel.dev/guide/environment-variables)
- [Beszel GitHub Repository — henrygd/beszel](https://github.com/henrygd/beszel)
- [NIST SP 800-131A Rev. 2 — Transitioning the Use of Cryptographic Algorithms and Key Lengths](https://csrc.nist.gov/publications/detail/sp/800-131a/rev-2/final)
