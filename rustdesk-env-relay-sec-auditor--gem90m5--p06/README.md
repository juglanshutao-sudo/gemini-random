# RustDesk 自建中继 (`hbbs`/`hbbr`) `.env` 离线安全配置审计器

- **项目编号**：`rustdesk-env-relay-sec-auditor--gem90m5--p06`（批次 `20270101-gem-90m5` · 槽位 `P06`）
- **分类**：C · 工程安全/开发运维实用工具
- **配额标签**：真实需求证据
- **入口文件**：`audit_rustdesk.py`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

针对自建 RustDesk 远程桌面中继服务器 `.env` 的离线安全审计工具，覆盖 ENCRYPTED_ONLY (-k _) 防带宽盗用、Ed25519 KEY 缺失/弱密钥、明文 API_SERVER、0.0.0.0 暴露、开放注册与 DB_URL TLS 校验（8 项规则 RD-01..08）。

## 真实需求证据

RustDesk 自建社区高频出现未加 `-k _` 导致中继带宽被公网盗刷、21114 管理端口暴露公网及开放注册被滥用的真实运维安全事件。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：根据独立评审补齐 RD-02 缺失/空 KEY 检出、RD-04 独立拦截 API_BIND_HOST=0.0.0.0、RD-08 扩展支持 PostgreSQL 与多款 SSL 模式，并完善非 JSON 模式逐条发现明细输出。

## 权威参照

- [RustDesk Documentation — Self-Host Security & Key Enforcement](https://rustdesk.com/docs/en/self-host/)
- [RustDesk Server GitHub Repository](https://github.com/rustdesk/rustdesk-server)
- [CIS Docker & Self-Hosted Network Exposure Benchmark](https://www.cisecurity.org/cis-benchmarks)
