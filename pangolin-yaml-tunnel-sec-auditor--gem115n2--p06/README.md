# Pangolin (config.yml) WireGuard 隧道网关离线安全审计器

- **项目编号**：`pangolin-yaml-tunnel-sec-auditor--gem115n2--p06`
- **所属批次**：`20270102-gem-115n2`（Slot `P06`）
- **类别**：C. 真实需求安全审计与协议调试器
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`audit_pangolin.py`
- **独立评审数**：1 名独立只读子智能体

## 项目摘要

面向自托管 Pangolin + Gerbil WireGuard 反向代理网关 config.yml 的 10 条确定性安全审计器，覆盖低熵 server.secret、HTTP 控制台、公开注册、setup_token 残留、回环/IPv6 端点、SMTP TLS 与通配 trusted_proxies CIDR 伪造风险。

## 复现与验证

```bash
python3 audit_pangolin.py --self-test
```

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审 B 意见：在 PG-01 加入 len(set(secret))<8 低熵检测、在 PG-05 补全 127.0.0.1/::/::1 校验、在 PG-07 拦截缺失 smtp_secure、在 PG-08 拦截 0.0.0.0/0 与 ::/0 通配 CIDR，重跑 --self-test 10/10 检出。

## 权威参照（≥3）

- [Pangolin Official GitHub Repository (Tunneled Reverse Proxy)](https://github.com/fosrl/pangolin)
- [Pangolin Documentation — Configuration Reference](https://docs.fossorial.io/)
- [CIS Benchmark & OWASP Reverse Proxy Hardening Guidance](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html)
