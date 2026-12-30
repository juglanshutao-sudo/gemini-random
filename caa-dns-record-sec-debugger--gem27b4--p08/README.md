# RFC 8659 DNS CAA 记录离线安全审计与签发策略模拟器

- **项目 ID**：`caa-dns-record-sec-debugger--gem27b4--p08`
- **所属批次**：`20261230-gem-27b4`（槽位 `P08`）
- **类别**：`C` — 真实运维安全与配置合规审计工具
- **当前阶段**：`V3`（已完成，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式 RFC 8659 DNS Certification Authority Authorization (CAA) 记录语法审计与 CA 签发策略模拟器，严格实现标准证书与通配符证书的 issue/issuewild 语义隔离、critical 标志位检测、无引号 DNS 单值兼容与 iodef 上报 URI 校验。

## 真实需求证据

真实域名与证书运维痛点：错误配置 CAA 记录（如漏配 issuewild 或误设未知 critical 标志）会导致 Let's Encrypt / DigiCert 自动续期失败引发线上 HTTPS 证书过期事故，变更前需离线模拟验证。

## 复现与验证

```bash
使用浏览器打开 index.html（已通过 Node vm.Script 与 RFC 8659 功能回归测试）
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 1 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #1 发现 2 个 MAJOR（仅配 issuewild 无 issue 时标准证书误判为 DENY 违反 RFC 8659 §4.2-4.3、不支持无引号单值语法）及 1 个 MINOR（加强 iodef 邮箱/域名格式校验）；V3 已全部修复并通过 Node 功能回归测试。

## 权威参照（≥ 3 项）

- [RFC 8659 — DNS Certification Authority Authorization (CAA) Resource Record](https://datatracker.ietf.org/doc/html/rfc8659)
- [Let's Encrypt — Certificate Authority Authorization (CAA)](https://letsencrypt.org/docs/caa/)
- [SSLMate CAA Record Generator](https://sslmate.com/caa/)
