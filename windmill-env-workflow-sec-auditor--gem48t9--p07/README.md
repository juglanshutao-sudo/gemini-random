# Windmill 开源工作流编排平台 .env 生产安全配置审计器

- **项目编号**：`windmill-env-workflow-sec-auditor--gem48t9--p07`（Batch 48 / `20261231-gem-48t9` / `P07`）
- **类别**：C. 真实需求安全审计与协议调试工具
- **入口文件**：`audit_windmill.py`
- **探索研发**：否 | **真实需求证据**：是 | **独立评审数**：1

## 项目简介

面向自托管 Windmill 工作流编排平台的 .env 安全审计器，覆盖 DATABASE_URL SSL、SUPERADMIN_SECRET 熵值与未设置提醒、DISABLE_NSJAIL 沙箱逃逸与公开注册风险。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 1 名独立只读评审员审计。
- **V3**：采纳独立评审 #2 修复：升级引号感知 .env 解析器、对齐文档规则清单、新增 SUPERADMIN_SECRET 未配置 LOW 提示与 URL 密码 unquote，自测全过。

## 真实权威参照

- [Windmill Docs: Self-Hosting & Environment Variables](https://www.windmill.dev/docs/advanced/self_host)
- [Windmill GitHub Repository](https://github.com/windmill-labs/windmill)
- [CIS Docker & Container Security Benchmarks](https://www.cisecurity.org/benchmark/docker)
