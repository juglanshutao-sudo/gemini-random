# Netdata (netdata.conf) 实时监控代理离线安全配置审计器 CLI

- **项目 ID**: `netdata-conf-monitor-sec-auditor--gem111i8--p06`
- **所属批次**: `20270102-gem-111i8`（槽位 `P06`，类别 `C · 离线安全审计与配置调试工具`）
- **入口文件**: `audit_netdata.py`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

纯 Python 离线审计器，解析 INI 风格 netdata.conf（支持 # 与 ; 行尾注释），覆盖公网绑定与 IPv6 回环精准区分、ACL 通配符放行、TLS 证书缺失、无鉴权 Streaming API 与历史日志权限等 8 项安全基线规则。

## 真实需求证据

Netdata（GitHub 73k+ Stars）默认监听 19999 端口且无内建登录鉴权，Shodan 长期暴露数万台公网未鉴权仪表盘，泄漏主机拓扑、进程与内核指标，急需 CI/CD 离线审计 bind to、allow connections from、TLS 证书与 streaming API key。

## 运行与自测

```bash
python3 audit_netdata.py --self-test
```

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（B）给出 MAJOR_FIX：指出 3 处解析与严重度缺陷——[::1]:19999 方括号 IPv6 回环误报、INI 分号 ; 行内注释未剥离、以及 '::' 子串匹配导致全局 IPv6 地址 [2001:db8::1]:19999 被误判为 HIGH 通配符。
- **V3**: 完整修复上述 3 处缺陷，新增边界实测验证 [::1]:19999 零误报、[web] ; comment 正确解析、[2001:db8::1]:19999 精确评为 MEDIUM，且 --self-test 全项 PASS（hardened_score=100, exposed_findings=8）。

## 权威参照（≥ 3 条）

- [Netdata Documentation — Securing Netdata & Web Server Access Lists](https://learn.netdata.cloud/docs/netdata-agent/securing-netdata-agents/)
- [Netdata Documentation — netdata.conf Web Section Reference](https://learn.netdata.cloud/docs/netdata-agent/configuration/)
- [CIS Linux Benchmark — Network Services & Monitoring Agent Exposure](https://www.cisecurity.org/cis-benchmarks)
