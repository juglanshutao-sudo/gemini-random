# Squid 代理 ACL 与开放转发安全审计器 CLI

- **项目 ID**：`squid-proxy-acl-sec-auditor--gem18e5--p05`
- **所属批次**：`20261230-gem-18e5`（槽位 `P05`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`
- **真实需求证据**：企业正向/出口代理配置 Squid 时极易因 http_access allow all、缺失 Safe_ports/SSL_ports 前置拦截或暴露 cache_object 导致开放代理滥用与内网 SSRF（CWE-441 / CWE-918），离线 CI 静态审计为高频运维刚需。

## 项目简介

零依赖离线 Squid squid.conf 安全审计 CLI（规则 SQD-001 至 SQD-007），检测开放代理、CONNECT 隧道滥用、规则顺序失效、缓存管理端口暴露与信息泄露。

## 使用与验证

运行 `python3 squid_sec_audit.py --self-test` 执行内置正反例回归测试，或 `python3 squid_sec_audit.py <path/to/squid.conf> --json` 审计配置文件。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2（MAJOR）：V1 中标量指令首次出现即锁定未按 Squid last-wins 语义处理；deny !Safe_ports 与 deny CONNECT !SSL_ports 未校验是否位于首条 allow 之前；未捕获 http_access allow all !bad；行内 # 剥离可能误伤不含前导空白的 URL/注释。
- **V3**：全面按 Squid 语义修复：标量指令 last-wins 覆盖、校验 Safe_ports/SSL_ports 拒绝规则必须先于首条 allow、新增 allow all !bad 开放代理检测、实现空白感知的 # 注释剥离；--self-test 全通过（bad=7, good=0）。

## 权威参照（≥3）

- [Squid Cache Official Access Controls Documentation](https://wiki.squid-cache.org/SquidFaq/SquidAcl)
- [Squid Configuration Reference (http_access / Safe_ports / SSL_ports)](https://www.squid-cache.org/Doc/config/http_access/)
- [CIS / NIST Web Proxy Hardening Guidelines (SP 800-41 Rev. 1)](https://csrc.nist.gov/pubs/sp/800/41/r1/final)
