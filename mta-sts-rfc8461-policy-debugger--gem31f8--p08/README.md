# RFC 8461 MTA-STS 邮件传输安全策略交互式合规调试器

- **项目编号**：`mta-sts-rfc8461-policy-debugger--gem31f8--p08`（Batch `20261230-gem-31f8` / `P08`）
- **类别**：`C` — 真实工程安全与协议合规审计器
- **状态**：`已完成 (V3)` | **入口**：`index.html`
- **独立评审**：1 名只读独立子智能体评审

## 简介
面向邮件运维与安全团队的浏览器端 RFC 8461 MTA-STS 策略文件（/.well-known/mta-sts.txt）合规调试器，实时校验 version: STSv1、mode 策略、mx 通配符语法、max_age 缓存边界、重复单值键及键值大小写规范，全量使用 textContent 防 XSS。

## 真实验证记录
- `Node vm.Script OK; RFC 8461 presets & XSS-safe textContent verified`

## V0–V3 迭代日志
- V0: 依据 RFC 8461 §3.2 梳理 MTA-STS 策略解析规范与常见邮件 TLS 降级误配场景。
- V1: 实现纯前端交互调试器与多套真实/畸形/XSS 测试预设，通过 Node vm.Script 校验。
- V2: 独立评审员 #1 确认核心规则与 XSS 防护安全，指出重复 mode 覆盖、大小写/前导空格键与孤立 CR 换行细节。
- V3: 修复 /\r\n?/ 换行归一化、RFC8461-KEY-CASE 告警与首个 mode 保留机制，复验 Node 语法通过。

## 权威参照
- IETF RFC 8461: SMTP MTA Strict Transport Security (MTA-STS) (September 2018)
- IETF RFC 8460: SMTP TLS Reporting (TLSRPT)
- Google Workspace Admin Help: Enhance Email Security with MTA-STS and TLS Reporting
