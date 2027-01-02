# P10 · Jaeger v2 (OTel) Collector YAML 与 .env 离线安全基线审计器

- **项目 ID**: `jaeger-collector-yaml-sec-auditor--gem113k0--p10`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `C` — 真实工程安全审计与协议诊断工具
- **入口文件**: `jaeger_auditor.py`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `1`

## 项目简介

离线审计 Jaeger v2（OpenTelemetry Collector 架构）config.yaml 与 .env，支持 ${env:VAR} 占位符展开与 8 条安全基线（公网明文 OTLP 接收器、jaeger_query 无 TLS/Auth、全局递归 insecure_skip_verify、通配 CORS、硬编码凭据、公网 pprof/zpages、缺 memory_limiter 与 debug 日志泄露）。

## 真实需求证据

真实生产痛点：Jaeger v2 全面迁移至 OpenTelemetry Collector 配置架构后，运维人员在配置 OTLP 接收器、jaeger_query UI、Elasticsearch/Kafka 存储认证与 pprof/zpages 调试扩展时易遗漏 TLS、关闭证书校验或遗漏 memory_limiter 造成敏感链路泄露与 OOM。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（B）指出 5 项缺陷（Needs-Fix）：_is_public_ep 将 IPv6 环回 ::1:4317 误判为公网、JAEGER-002 未检 tls.insecure、JAEGER-003 未递归覆盖 receivers 与字符串 'true'、未展开 ${env:VAR} 占位符、.env 中 $ 开头明文密码逃逸检测。
- **V3**: 重写主机解析精准放行 ::1/[::1]/127.0.0.1/localhost、补充 jaeger_query insecure TLS 检查、递归扫描全配置段 insecure_skip_verify、展开 ${env:VAR} 并收紧密钥正则仅豁免 ${...}；全部 8 条规则及回归用例通过。

## 权威参照（≥3）

- [Jaeger v2 Official Documentation — Configuration & Architecture](https://www.jaegertracing.io/docs/2.0/architecture/)
- [OpenTelemetry Collector Security Best Practices](https://opentelemetry.io/docs/security/config-best-practices/)
- [OpenTelemetry Collector Memory Limiter Processor](https://github.com/open-telemetry/opentelemetry-collector/tree/main/processor/memorylimiterprocessor)
