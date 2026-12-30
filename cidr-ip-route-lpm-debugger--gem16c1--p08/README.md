# CIDR IPv4 路由表最长前缀匹配（LPM）调试器 (`cidr-ip-route-lpm-debugger--gem16c1--p08`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P08` · **类别**：`C（工程效率与开发者工具）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`1`
- **入口文件**：`index.html`

## 简介

纯前端零依赖 IPv4 CIDR 路由表解析、最长前缀匹配（LPM）决策树与重叠/重复/非规范主机位静态 Lint 调试器。

## 真实需求证据

云 VPC 路由表、Kubernetes CNI 与边界防火墙排障时，工程师经常需要离线验证给定目标 IP 命中哪条 CIDR 最长前缀路由并排查非规范主机位、重复前缀与子网重叠问题。

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：独立评审员 #1 发现 nexthop 与错误行未转义即拼入 innerHTML 导致 DOM XSS（CRITICAL），且缺失重叠前缀检测与非法 metric 告警。
- **V3 修复与复验**：新增 escHtml() 全面转义所有动态字段根除 XSS，补充子网/超网重叠前缀检测与非数字 metric 告警，Node.js 实测 XSS 拦截与 LPM 匹配通过。

## 权威参照

- [RFC 4632 — Classless Inter-domain Routing (CIDR): The Internet Address Assignment and Aggregation Plan](https://datatracker.ietf.org/doc/html/rfc4632)
- [AWS VPC Documentation — Route Table Evaluation & Longest Prefix Match](https://docs.aws.amazon.com/vpc/latest/userguide/VPC_Route_Tables.html)
- [Linux ip-route(8) Manual Page](https://man7.org/linux/man-pages/man8/ip-route.8.html)
