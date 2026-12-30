# n8n 工作流自动化 .env 安全配置审计器

- **项目 ID**：`n8n-env-workflow-sec-auditor--gem41k8--p10`
- **批次**：`20261231-gem-41k8`（槽位 `P10`）
- **分类**：C — 真实需求安全审计与协议诊断工具
- **入口文件**：`audit_n8n.py`
- **独立评审数**：1
## 简介

针对自托管 n8n 工作流引擎的 .env 静态安全审计 CLI，覆盖加密密钥缺失/过弱、关闭安全 Cookie、明文 HTTP、Code 节点读取 process.env、通配 npm 外部包及高危 Node 内置模块（child_process/fs/vm）。

## 真实需求证据

n8n 官方安全文档与社区自托管实践多次警示：开启 NODE_FUNCTION_ALLOW_BUILTIN=* 或关闭 N8N_BLOCK_ENV_ACCESS_IN_NODE 可令工作流编辑器直接演变为宿主机 RCE 与密钥窃取面。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `audit_n8n.py` 核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员代码/安全/统计审计。
- **V3**：V2 独立评审发现逗号列表含 * 漏报及缺失 NODE_FUNCTION_ALLOW_BUILTIN 检查（MAJOR）；V3 改为拆分列表并新增 N8N-008 拦截 */child_process/fs/vm/net，同时放宽 N8N_PROTOCOL 前缀检测，对抗回归与 --self-test 全通过。

## 权威参照

- [n8n Docs — Security Environment Variables](https://docs.n8n.io/hosting/configuration/environment-variables/security/)
- [n8n Docs — Deployment Environment Variables](https://docs.n8n.io/hosting/configuration/environment-variables/deployment/)
- [OWASP Server-Side Request Forgery & Sandbox Hardening](https://owasp.org/www-project-top-ten/)
