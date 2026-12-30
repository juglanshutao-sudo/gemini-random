# Varnish VCL 缓存投毒与 PURGE ACL 安全审计器 CLI

- **项目 ID**：`varnish-vcl-cache-sec-auditor--gem19f3--p05`
- **所属批次**：`20261230-gem-19f3`（槽位 `P05`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`
- **真实需求证据**：Varnish 作为边缘反向代理，若 PURGE/BAN 缺失 ACL 保护或未清理 X-Forwarded-Host 等非键控头，将直接引发 Web 缓存投毒与未授权清缓存 DoS（PortSwigger 经典高危面），离线 VCL CI 审计是高频工程刚需。

## 项目简介

零依赖离线 Varnish VCL 安全审计 CLI（规则 VAR-001 至 VAR-006），采用字符串感知单遍词法分析器检测无 ACL 保护的 PURGE/BAN、Web 缓存投毒头、全网 ACL、认证响应误缓存与通配后端。

## 使用与验证

运行 `python3 varnish_sec_audit.py --self-test` 执行对抗自测，或 `python3 varnish_sec_audit.py <default.vcl> --json` 审计 VCL 文件。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2（CRITICAL）：V1 块提取被字符串内的 '}' 截断；VAR-001 全局搜索 client.ip ~ 易被无关分支绕过且漏报正则 req.method ~ "PURGE|BAN"；VAR-002 单个 unset 可掩盖其它投毒头；VAR-003 漏报 ::0/0；同名 sub 被覆盖；VAR-004 仅匹配 Authorization 出现未校验 return(pass)。
- **V3**：重写为字符串感知单遍词法分析器（支持 "..." 与 {"..."}）、拼接同名 sub 块、在 PURGE/BAN 分支内校验 client.ip ~、逐头检测缓存投毒、用 ipaddress 校验 prefixlen<=1 ACL、要求 Authorization 分支显式 return(pass) 并补齐 :: 后端检查；--self-test PASS（bad=6, good=0）。

## 权威参照（≥3）

- [Varnish Cache Official VCL Reference & Security Guide](https://varnish-cache.org/docs/trunk/users-guide/vcl.html)
- [PortSwigger Research — Practical Web Cache Poisoning](https://portswigger.net/research/practical-web-cache-poisoning)
- [Varnish Purging & ACL Best Practices](https://varnish-cache.org/docs/trunk/users-guide/purging.html)
