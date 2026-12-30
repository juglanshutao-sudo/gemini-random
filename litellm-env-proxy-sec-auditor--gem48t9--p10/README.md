# LiteLLM Proxy 开源大模型网关 .env 生产安全配置审计器

- **项目编号**：`litellm-env-proxy-sec-auditor--gem48t9--p10`（Batch 48 / `20261231-gem-48t9` / `P10`）
- **类别**：C. 真实需求安全审计与协议调试工具
- **入口文件**：`audit_litellm.py`
- **探索研发**：否 | **真实需求证据**：是 | **独立评审数**：1

## 项目简介

面向自托管 LiteLLM Proxy 大模型网关的 .env 安全审计器，检测主密钥/盐值熵与顺序数字弱密钥、数据库与 Redis(含 REDIS_URL) 加密认证、调试日志与裸 IPv6 暴露。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 1 名独立只读评审员审计。
- **V3**：采纳独立评审 #2 修复：升级引号感知 .env 解析器、新增顺序数字/字母 sk- 弱密钥检测与 REDIS_URL 审计规则并对齐盐值说明，自测全过。

## 真实权威参照

- [LiteLLM Docs: Proxy Server Security & Environment Variables](https://docs.litellm.ai/docs/proxy/configs)
- [LiteLLM GitHub Repository](https://github.com/BerriAI/litellm)
- [OWASP Top 10 for LLM Applications](https://owasp.org/www-project-top-10-for-large-language-model-applications/)
