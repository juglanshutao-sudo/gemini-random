# Blocky (config.yml) DNS 代理与广告拦截离线安全审计器

- **项目编号**：`blocky-yaml-dns-proxy-sec-auditor--gem97u3--p07`
- **所属批次**：`20270101-gem-97u3`（槽位 `P07`，分类 `C` · 真实生态配置与协议离线安全审计工具）
- **入口文件**：`auditor.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：`V3 已完成`

## 核心摘要

面向真实 Go DNS 代理 Blocky config.yml 的离线安全审计工具，检测 BK-001~BK-007（明文上游 DNS、未鉴权公网 HTTP API、全网卡 DNS 开放解析风险、HTTP 明文拦截列表、无界查询日志留存、ECS 客户端子网隐私泄露与明文 bootstrapDns）。

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 1 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应独立评审（B）：支持列表型 ports.http/ports.dns 及 IPv6 [::]: 通配监听；修复 Python bool 继承 int 导致的 logRetentionDays=true 误判；支持 str/list/dict 型 bootstrapDns 与旧版 upstreams.default；清理冗余变量；自测全通过（高危 33 分/7 项，加固 100 分/0 项）。

## 权威参照（≥ 3 项）

- [0xERR0R Blocky Official Configuration Documentation](https://0xerr0r.github.io/blocky/latest/configuration/)
- [RFC 8484 — DNS Queries over HTTPS (DoH) & RFC 7858 (DoT)](https://datatracker.ietf.org/doc/html/rfc8484)
- [US-CERT Alert TA13-088A — DNS Amplification Attacks Mitigation](https://www.cisa.gov/news-events/alerts/2013/03/29/dns-amplification-attacks)
