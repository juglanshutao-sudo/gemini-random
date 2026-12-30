# Envoy Proxy 配置安全策略检查器 (`envoy-proxy-sec-lint--gem16c1--p06`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P06` · **类别**：`C（工程效率与开发者工具）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`1`
- **入口文件**：`envoy_sec_lint.py`

## 简介

零依赖 YAML/JSON Envoy 配置静态审计器，按 listener/cluster/cors 作用域检测 admin 公网暴露、弱 TLS、明文 listener、宽泛 CORS、缺失 XFF 防护及无 CA 校验。

## 真实需求证据

Service Mesh 与边缘代理广泛采用 Envoy，但 admin 端口暴露 0.0.0.0、缺失 trusted_ca 或宽泛 CORS 是高发生产事故来源（参见 Envoy Security Posture 文档），CI 静态门禁需快速检出 6 类风险。

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：独立评审员 #2 指出 in_admin 状态机脆弱、ENV-004 未限定 cors 上下文导致普通路由误报、ENV-005 忽略 xff_num_trusted_hops、ENV-003 非按 listener 粒度（MAJOR）。
- **V3 修复与复验**：重构顶级缩进状态机与 JSON 安全解析，按 listener/cluster/cors 精确作用域并支持 xff_num_trusted_hops 与 http:// 域名前缀检测，2/2 自测通过。

## 权威参照

- [Envoy Proxy — Security Posture & Hardening](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/security/secpos)
- [Envoy Proxy — Administration Interface Security](https://www.envoyproxy.io/docs/envoy/latest/operations/admin)
- [Envoy Proxy — HTTP Connection Manager (use_remote_address & XFF)](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/headers)
