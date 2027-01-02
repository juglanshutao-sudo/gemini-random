# Ory Oathkeeper (config.yaml) 零信任网关离线安全审计器

- **项目编号**：`ory-oathkeeper-yaml-proxy-sec-auditor--gem115n2--p05`
- **所属批次**：`20270102-gem-115n2`（Slot `P05`）
- **类别**：C. 真实需求安全审计与协议调试器
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`audit_oathkeeper.py`
- **独立评审数**：1 名独立只读子智能体

## 项目摘要

针对 Ory Oathkeeper IAP 反向代理 config.yaml 的 11 条确定性离线安全审计规则（覆盖 API 暴露、TLS 开关、CORS 通配凭证、noop/allow 鉴权、JWT none/HS* 算法、HTTP JWKS 与敏感日志泄漏），自测高危 11 项/0 分、合规 0 项/100 分。

## 复现与验证

```bash
python3 audit_oathkeeper.py --self-test
```

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审 B 意见：修正文档字符串规则数（10→11）、修复 config: None 空配置崩溃、在 OK-07 补全 HS256/384/512 对称算法告警、在 OK-01/OK-02 校验 tls.enabled != False，重跑 --self-test 全量通过。

## 权威参照（≥3）

- [Ory Oathkeeper Official Documentation — Configuration & Security](https://www.ory.sh/docs/oathkeeper/configure-deploy)
- [Ory Oathkeeper GitHub Repository (Zero-Trust Identity & Access Proxy)](https://github.com/ory/oathkeeper)
- [OWASP API Security Top 10 (2023) — Broken Authentication & Misconfiguration](https://owasp.org/API-Security/)
