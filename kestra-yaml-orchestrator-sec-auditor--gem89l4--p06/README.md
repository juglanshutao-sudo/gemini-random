# Kestra 工作流编排器 `application.yml` 离线安全配置审计器

- **项目编号**：`kestra-yaml-orchestrator-sec-auditor--gem89l4--p06`（Batch `20270101-gem-89l4` / 槽位 `P06`）
- **类别**：C — 离线安全配置审计与协议调试工具
- **当前阶段**：`V3`（已完成，独立评审：1 名）
- **入口文件**：`auditor.py`

## 概述
针对 Kestra 数据与任务编排器 YAML 配置的静态安全审计 CLI，覆盖 KES-001 至 KES-008（Basic Auth/OIDC 认证、弱口令、CORS 通配符、JDBC 明文传输与硬编码密码、Docker privileged/host 网络逃逸与 Micronaut 敏感端点暴露）。V3 补齐畸形 YAML 异常捕获 KES-000、扁平点分键支持、OIDC/SSO 误报抑制及全数据源遍历。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见，捕获 yaml.YAMLError 返回 KES-000，增强 _get() 支持 Micronaut 扁平点分键语法，当配置 OIDC/SSO 时抑制 KES-001 误报，并遍历全部 datasources 节点而非仅 postgres/mysql。

## 参考资料
- [Kestra Official Documentation — Configuration & Security](https://kestra.io/docs/configuration)
- [Micronaut Security Documentation — Authentication & Endpoints](https://micronaut-projects.github.io/micronaut-security/latest/guide/)
- [CIS Docker Benchmark — Container Runtime Security (Privileged & Host Network)](https://www.cisecurity.org/benchmark/docker)
