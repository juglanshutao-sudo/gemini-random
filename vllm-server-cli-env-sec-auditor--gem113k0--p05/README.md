# P05 · vLLM 推理服务 CLI / YAML / .env 离线安全基线审计器

- **项目 ID**: `vllm-server-cli-env-sec-auditor--gem113k0--p05`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `C` — 真实工程安全审计与协议诊断工具
- **入口文件**: `vllm_auditor.py`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `1`

## 项目简介

离线审计 vLLM OpenAI 兼容推理服务的 CLI 启动命令、YAML 配置与 .env 文件，覆盖 8 条核心规则（无鉴权/弱 API Key、公网无 TLS、--trust-remote-code RCE、过宽本地媒体路径前缀、通配 CORS、运行时 LoRA 注入、无界上下文 DoS、明文 HF_TOKEN）并输出 0–100 安全评分。

## 真实需求证据

真实生产痛点：vLLM OpenAI 兼容服务在社区与企业部署中频繁暴露无鉴权 0.0.0.0 监听、--trust-remote-code 任意代码执行、过宽 --allowed-local-media-path 本地文件读取、通配 CORS 与明文 HF_TOKEN 泄露风险（见 vLLM 官方 Security Docs 与 CVE/GHSA 公告）。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）指出 4 项边界漏洞（Needs-Fix）：--trust-remote-code 后接位置参数会被误当成标志值、引号内 # 注释解析不准确、VLLM-004 未检查子路径如 /etc/secret、VLLM-005 未拆分逗号分隔的 CORS 列表。
- **V3**: 引入 BOOL_CLI_FLAGS 显式布尔标志表与 shlex 异常处理、引号感知 .env 解析、PurePosixPath 前缀路径匹配及多格式 CORS 通配符解析；全部 8 条规则及回归断言自测通过。

## 权威参照（≥3）

- [vLLM Official Documentation — Security Best Practices](https://docs.vllm.ai/en/latest/deployment/security.html)
- [vLLM OpenAI-Compatible Server CLI Arguments](https://docs.vllm.ai/en/latest/serving/openai_compatible_server.html)
- [OWASP Top 10 for Large Language Model Applications](https://genai.owasp.org/llm-top-10/)
