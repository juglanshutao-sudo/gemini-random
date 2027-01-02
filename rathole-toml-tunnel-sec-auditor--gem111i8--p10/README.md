# Rathole (server.toml / client.toml) 内网穿透隧道离线安全审计器 CLI

- **项目 ID**: `rathole-toml-tunnel-sec-auditor--gem111i8--p10`
- **所属批次**: `20270102-gem-111i8`（槽位 `P10`，类别 `C · 离线安全审计与配置调试工具`）
- **入口文件**: `audit_rathole.py`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

纯 Python 离线审计器，解析 Rathole TOML 配置并核查 7 项安全基线：弱/默认 token 熵值、Noise/TLS 加密缺失、公网全接口绑定、危险内网端口直通、heartbeat_timeout/heartbeat_interval <= 0 异常配置及 pkcs12_password 明文口令。

## 真实需求证据

Rathole（GitHub 10k+ Stars，Rust 高性能反向代理内网穿透工具）在自托管场景中常见 default_token 弱口令、未启用 Noise/TLS 传输加密、服务绑定 0.0.0.0 暴露敏感内网端口、关闭心跳超时（heartbeat_timeout <= 0）及明文硬编码 pkcs12_password 等安全隐患。

## 运行与自测

```bash
python3 audit_rathole.py --self-test
```

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（B）给出 MINOR_FIX：建议将 heartbeat_timeout/heartbeat_interval 非正数（<=0）及 pkcs12_password 明文/弱口令纳入告警。
- **V3**: 补齐 heartbeat 非正数校验与 pkcs12_password 审计规则，复跑 --self-test 全部 PASS（secure_score=100, insecure_findings=7, tls_missing_root_flagged=true）。

## 权威参照（≥ 3 条）

- [Rathole Official Documentation — Configuration & Security (Noise / TLS)](https://github.com/rapiz1/rathole/blob/main/docs/configuration.md)
- [Noise Protocol Framework Specification (Revision 34)](https://noiseprotocol.org/noise.html)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
