# Linux systemd-resolved DNSSEC 与 DNS-over-TLS 离线安全审计器

- **项目 ID**：`systemd-resolved-dnssec-sec-auditor--gem28c5--p10`
- **所属批次**：`20261230-gem-28c5`（槽位 `P10`）
- **类别**：`C` — 真实需求驱动的离线安全与配置审计工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`resolved_auditor.py`

## 简介

离线审计 Linux /etc/systemd/resolved.conf 及其 drop-in 配置，检测 LLMNR/mDNS 局域网投毒攻击面、DNSSEC 禁用或降级、DNSOverTLS 缺失或非严格模式、未加密回退 DNS 与禁用 DNSStubListener。

## 真实需求证据

真实需求证据：Responder 等内网横向移动工具长期利用默认开启的 LLMNR/mDNS 窃取 NTLMv2 哈希，企业 Linux 工作站与服务器安全加固亟需自动化校验 resolved.conf 的加密解析与协议关闭状态。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #2 MINOR 已全量修复并复验：支持 SNI 安全的空白前缀行内注释剥离（保护 `1.1.1.1#cloudflare-dns.com`）与 DNSSEC/DNSOverTLS 合法值白名单校验（--self-test 全通过）。

## 快速运行与复现

```bash
python3 resolved_auditor.py --self-test
```

## 权威参照（≥ 3 个）

- [resolved.conf(5) — systemd Manual Page](https://www.freedesktop.org/software/systemd/man/latest/resolved.conf.html)
- [MITRE ATT&CK T1557.001 — LLMNR/NBT-NS Poisoning and SMB Relay](https://attack.mitre.org/techniques/T1557/001/)
- [RFC 7858 — Specification for DNS over Transport Layer Security (TLS)](https://datatracker.ietf.org/doc/html/rfc7858)
