# BIMI (default._bimi) 与 VMC 邮件品牌徽标安全策略离线调试器

- **项目 ID**：`bimi-vmc-email-brand-sec-debugger--gem29d6--p08`
- **所属批次**：`20261230-gem-29d6`（槽位 `P08`）
- **类别**：`C` — 真实需求驱动的离线安全与配置审计工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

纯离线浏览器端 BIMI TXT 记录与前置 DMARC 策略联合审计与渲染决策模拟器，严格校验 v=BIMI1 / v=DMARC1 首标签顺序、重复标签冲突、HTTPS SVG Tiny P/S 与 VMC .pem 链接合法性及 DMARC 100% 强制执行前提。

## 真实需求证据

真实需求证据：企业邮箱管理员在为 Gmail、Apple Mail、Yahoo 部署 BIMI 认证品牌徽标防钓鱼时，常因 DMARC pct<100、p=none、重复标签或非标准 HTTPS SVG/VMC 证书路径导致徽标静默不显示。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #1 MINOR 已全量修复并复验：补充 DMARC 重复标签告警、强制校验 `v=` 为首标签、严格整数校验 `pct=100`（拒绝 `100.0`）并收紧域名正则（支持 punycode/端口且拒绝 `..`）。

## 快速运行与复现

```bash
node -e "const fs=require('fs'),vm=require('vm');new vm.Script(fs.readFileSync('index.html','utf8').match(/<script>([\s\S]*?)<\/script>/)[1])"
```

## 权威参照（≥ 3 个）

- [IETF Draft — Brand Indicators for Message Identification (BIMI)](https://datatracker.ietf.org/doc/draft-brand-indicators-for-message-identification/)
- [BIMI Group — Implementation Guide & VMC Requirements](https://bimigroup.org/implementation-guide/)
- [RFC 7489 — Domain-based Message Authentication, Reporting, and Conformance (DMARC)](https://datatracker.ietf.org/doc/html/rfc7489)
