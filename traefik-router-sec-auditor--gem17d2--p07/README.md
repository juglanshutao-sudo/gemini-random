# Traefik 静态 / 动态路由安全配置审计器

- **项目 ID**：`traefik-router-sec-auditor--gem17d2--p07`
- **批次**：`20261230-gem-17d2`（槽位 `P07`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **入口文件**：`traefik_sec_audit.py`
- **独立评审数**：1 名
## 项目简介

同时支持 YAML 与 TOML AST 解析的 Traefik 配置安全审计 CLI（规则 TRF-001 至 TRF-006），精确审计 api.insecure、Docker 自动暴露、弱 TLS 版本及逐入口 :80 HTTPS 重定向。

## 真实需求证据

容器网关中 Traefik 的 api.insecure=true、exposedByDefault=true 与 insecureSkipVerify=true 是云原生渗透测试最常见的高危配置缺陷，需离线 CI 静态拦截。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #2（MAJOR）：V1 行级缩进状态机在 YAML/TOML 子表（如 api.other.insecure）上误报 TRF-001；TRF-005 仅匹配精确 ':80' 且全局共享重定向标志导致漏报。
- **V3（修复复验）**：重构为 PyYAML + Python 内置 tomllib 双 AST 解析器，精确判定 api.insecure、匹配任意末尾 :80 地址并逐 entryPoint 检查 HTTPS 重定向，YAML/TOML 双格式自测全通过。

## 真实权威参照

- [Traefik Proxy Official Documentation — Dashboard & API Security](https://doc.traefik.io/traefik/operations/api/)
- [Traefik Proxy Official Documentation — TLS Options](https://doc.traefik.io/traefik/https/tls/)
- [CIS Docker & Kubernetes Ingress Hardening Guidelines](https://www.cisecurity.org/benchmark/docker)
