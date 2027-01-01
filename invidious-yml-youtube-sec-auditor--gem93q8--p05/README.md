# Invidious config.yml 自托管视频前端离线安全配置审计器

- **项目编号**：`invidious-yml-youtube-sec-auditor--gem93q8--p05`（批次 `20270101-gem-93q8` / 槽位 `P05`）
- **类别**：`C` — 真实运维安全配置审计与协议调试器
- **入口文件**：`audit_invidious.py`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

面向自托管 Invidious 实例的 config.yml 离线安全审计器（10 项核心规则：hmac_key 熵值、PostgreSQL 凭证、host_binding/https_only、注册/管理接口暴露、重复键与解析错误检测），支持不安全配置 0 分/10 项告警与加固配置 100 分全通过。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：修复 Reviewer A 指出的 4 项解析边界：重复键扫描跳过 YAML 块标量 (|/>) 与多行引号字符串、支持双引号内转义 \" 注释剥离、支持浮点标量解析，并对非字典类型的 db 显式报 INV-00 结构错误。

## 真实权威参照

- [Invidious Official Configuration Documentation (config.example.yml)](https://docs.invidious.io/configuration/)
- [Invidious GitHub Repository & Security Advisories](https://github.com/iv-org/invidious)
- [OWASP Configuration & Secret Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
