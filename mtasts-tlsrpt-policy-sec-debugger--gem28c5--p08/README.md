# RFC 8461 MTA-STS 与 RFC 8460 TLS-RPT 邮件传输加密策略离线调试器

- **项目 ID**：`mtasts-tlsrpt-policy-sec-debugger--gem28c5--p08`
- **所属批次**：`20261230-gem-28c5`（槽位 `P08`）
- **类别**：`C` — 真实需求驱动的离线安全与配置审计工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

纯离线浏览器端 RFC 8461 MTA-STS 策略与 RFC 8460 TLS-RPT TXT 记录交互式审计与投递模拟器，严格校验单级通配 MX 匹配、重复键冲突、max_age 范围、TLS-RPT URI 安全性并实时模拟发件方 ALLOW/DENY 决策。

## 真实需求证据

真实需求证据：邮件服务器管理员在部署 Google/Microsoft/政府合规（BOD 18-01 / NCSC）要求的 MTA-STS 强制 TLS 策略时，常因单级通配符误解、重复字段或 max_age 语法错误导致退信或降级失效。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #1 MINOR 已全量修复并复验：新增重复 version/mode/max_age 冲突告警、严格 `^\d{1,10}$` 正整数 max_age 校验（≤0 报 HIGH）、严格 `v=TLSRPTv1(?:;|$)` 边界检查及禁止首尾连字符的 DNS 标签验证。

## 快速运行与复现

```bash
node -e "const fs=require('fs'),vm=require('vm');new vm.Script(fs.readFileSync('index.html','utf8').match(/<script>([\s\S]*?)<\/script>/)[1])"
```

## 权威参照（≥ 3 个）

- [RFC 8461 — SMTP MTA Strict Transport Security (MTA-STS)](https://datatracker.ietf.org/doc/html/rfc8461)
- [RFC 8460 — SMTP TLS Reporting (TLS-RPT)](https://datatracker.ietf.org/doc/html/rfc8460)
- [Google Workspace Admin Help — Enhance email security with MTA-STS and TLS reporting](https://support.google.com/a/answer/9261504)
