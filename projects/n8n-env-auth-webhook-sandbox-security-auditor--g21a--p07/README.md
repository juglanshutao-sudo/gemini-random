# n8n .env / config.json 离线安全配置审计器

- **批次 / 槽位**: `20261230-g21a` / `P07`
- **分类**: `C` ｜ **探索研发**: `False` ｜ **真实需求**: `True`
- **入口**: `src/auditor.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `not_applicable_cli_only`

## 简介

离线审计 n8n 环境变量与嵌套 JSON 配置，检测明文 HTTP/Webhook、不安全 Cookie、高危 Node 模块放行（child_process/fs/vm 等）、缺失或过短加密密钥及通配绑定。

## 核心机制

引号感知 .env 行内注释剥离与嵌套 JSON 扁平化解析，覆盖 ALLOW_EXTERNAL 与 ALLOW_BUILTIN 双沙箱向量。

## V2 基准与测试结果

通过行内注释绕过、引号内空白、高危模块清单与坏 JSON 异常处理单测。

## V2 独立对抗评审整改摘要

- 实现引号感知行内注释剥离与嵌套 JSON 扁平化。
- 检测缺失 N8N_ENCRYPTION_KEY、高危模块名单及 N8N_HOST 通配绑定并加入 --fail-on。

## 公开可核验真实需求证据

- https://github.com/n8n-io/n8n/security/advisories
- https://nvd.nist.gov/vuln/detail/CVE-2026-21858
- https://nvd.nist.gov/vuln/detail/cve-2026-33696
- https://nvd.nist.gov/vuln/detail/CVE-2026-33660
- https://nvd.nist.gov/vuln/detail/CVE-2026-27495

## 参考项目与文献

- https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables/security
- https://docs.n8n.io/deploy/host-n8n/configure-n8n/security/security-checklist
- https://docs.n8n.io/deploy/host-n8n/configure-n8n/security
- https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables
