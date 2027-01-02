# MicroBin（.env）自托管代码剪贴板安全配置审计器

- **项目编号**：`microbin-env-pastebin-sec-auditor--gem106d3--p10`（Batch 106 / `20270102-gem-106d3` / `P10`）
- **类别**：`C` — 真实安全需求配置审计与协议调试工具
- **入口文件**：`audit_microbin.py`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：`V3 已完成`

## 项目概述

面向真实自托管 Pastebin（MicroBin）暴露风险，离线审计 `.env` 环境变量的 9 项高危配置（未设置上传密码或弱口令、启用公开列表、未开启加密存储、关闭只读/焚毁限制、绑定公网 HTTP 无 TLS 与调试模式开启等）。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 B（PASS_WITH_FIXES）指出：`.env` 中带引号的密码值与行内注释若未先去引号（`_unquote`），会影响熵值估算与空密码识别。
4. **V3（修复与复验）**：新增 `_unquote` 解析与基于 `math.log2` 的香农熵校验，复跑自测通过：insecure_findings=9 (score=0)，hardened_score=100。

## 权威参照（≥3）

- [MicroBin Official Repository & Configuration Documentation](https://github.com/szabodanika/microbin)
- [MicroBin Docs — Server & Security Environment Variables](https://microbin.eu/docs/installation-and-configuration/configuration/)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
