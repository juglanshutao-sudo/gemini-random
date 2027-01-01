# Ollama `.env` / systemd 服务安全与资源配额审计器

- **项目编号**：`ollama-env-host-sec-auditor--gem84g9--p05`
- **所属批次**：`20270101-gem-84g9`（槽位 `P05`，类别 `C`）
- **探索研发**：否 | **真实需求证据**：是 | **独立评审数**：1
- **入口文件**：`ollama_sec_auditor.py`

## 简介

针对无内置鉴权的 Ollama 推理服务，离线审计 `.env`/systemd 环境变量中的全网卡暴露（OLLAMA_HOST）、CORS 通配/子域通配符（OLLAMA_ORIGINS）、调试日志泄露、并发/显存耗尽参数（OLLAMA_NUM_PARALLEL/MAX_LOADED_MODELS/KEEP_ALIVE）及临时目录模型存储风险，支持 JSON/文本报告与 CI 非零退出码。

## 运行与验证

运行 `python3 ollama_sec_auditor.py --self-test` 或 `python3 ollama_sec_auditor.py path/to/.env [--json]`。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-B 检出 5 项边界缺陷（引号后行内注释、`::1` 误报、`/tmp2` 前缀误报、子域 CORS 通配符漏检、CLI 缺非零退出码）→ V3 全部修复并新增自测用例，自测全通过（insecure=7 findings score=0, hardened=0 findings score=100）。

## 参考资料

- [Ollama Official Docs — FAQ & Environment Variables](https://github.com/ollama/ollama/blob/main/docs/faq.md)
- [Ollama Security Advisories & Exposure Discussions](https://github.com/ollama/ollama/security)
- [OWASP API Security Top 10 — Broken Authentication](https://owasp.org/API-Security/)
