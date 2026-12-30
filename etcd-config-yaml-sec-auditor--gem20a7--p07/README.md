# etcd 集群配置 YAML mTLS 与传输安全离线审计工具

- **项目编号**：`etcd-config-yaml-sec-auditor--gem20a7--p07`（Batch `20261230-gem-20a7` / `P07`）
- **类别**：`C` — 安全审计与配置治理
- **入口文件**：`etcd_sec_audit.py`
- **当前状态**：`已完成`（`V3`）

## 简介

离线审计 etcd YAML 配置文件的传输与认证安全工具，覆盖 client/peer 明文 http:// 检测、mTLS 开关与证书三件套完整性检查、auto-tls 自签禁用校验及 0.0.0.0/[::] 通配绑定告警。

## 真实需求证据

etcd 存储 Kubernetes 集群全部 Secret 与状态数据，CIS Kubernetes Benchmark 明确要求强制开启客户端/节点间 mTLS、禁用明文 HTTP 与 auto-tls，离线审计 etcd.conf.yml 具备直接生产价值。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #2 指出 3 个 MAJOR 问题：ETC-006 漏检 peer 0.0.0.0 与 IPv6 [::]、开启 client-cert-auth 但缺少 cert/key/ca 路径未告警、字符串 'false' 在 Python 真值判断下误报 auto-tls。
- **V3**：补齐严格布尔解析 _as_bool、覆盖 client/peer 双端 0.0.0.0 与 [::]、新增 ETC-007/ETC-008 证书三件套完整性检查及非零退出码，扩展 --self-test（bad=8, good=0, edge_cases=PASS）全量通过。

## 参考资料

- [etcd Docs — Transport security model](https://etcd.io/docs/latest/op-guide/security/)
- [etcd Docs — Configuration file flags](https://etcd.io/docs/latest/op-guide/configuration/)
- [CIS Kubernetes Benchmark — Section 2 (etcd)](https://www.cisecurity.org/benchmark/kubernetes)
