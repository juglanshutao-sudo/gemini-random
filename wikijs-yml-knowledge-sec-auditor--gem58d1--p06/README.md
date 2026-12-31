# Wiki.js 自托管知识库 config.yml 安全审计器

- **项目 ID**：`wikijs-yml-knowledge-sec-auditor--gem58d1--p06`
- **所属批次**：`20261231-gem-58d1`（槽位 `P06`）
- **分类**：C · 自托管配置与前端安全离线审计工具
- **入口文件**：`audit_wikijs.py`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

零依赖 Python CLI，离线审计 Wiki.js `config.yml` 配置，检测默认/弱数据库密码、关闭数据库 SSL、明文 HTTP/未启用 HTTPS、公网通配绑定、未限制信任代理及高风险调试日志级别，输出严重级别、行号与修复建议。

## 真实需求证据

Wiki.js 官方部署文档与 GitHub Discussions 长期记录自托管知识库在 `config.yml` 中未开启数据库 TLS、沿用弱口令或将 `bindIP: 0.0.0.0` 直接暴露公网引发的凭据与内网知识泄露风险。

## 实测与验收结果

- `python3 audit_wikijs.py --self-test` 输出 `PASS: 5/1/0`。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 审核 PASS：运行 `--self-test` 确认 `5/1/0` 精准检出，YAML 嵌套解析与安全规则边界处理稳健。
- **V3**：完成代码复检与文档归档，零阻塞缺陷，自测全部通过。

## 权威参照（≥ 3 项）

- [Wiki.js Docs — Configuration File (config.yml)](https://docs.requarks.io/install/config)
- [Wiki.js Docs — SSL & Reverse Proxy Hardening](https://docs.requarks.io/install/ssl)
- [OWASP Configuration & Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
