# Conduwuit (Matrix 联邦服务器) `conduwuit.toml` 离线安全配置审计器

- **项目编号**：`conduwuit-toml-matrix-sec-auditor--gem89l4--p07`（Batch `20270101-gem-89l4` / 槽位 `P07`）
- **类别**：C — 离线安全配置审计与协议调试工具
- **当前阶段**：`V3`（已完成，独立评审：1 名）
- **入口文件**：`auditor.py`

## 概述
基于 Python 标准库 tomllib 的 Conduwuit Matrix Homeserver 离线安全配置审计 CLI，检测 CDW-001 至 CDW-008（开放注册、弱注册令牌、残留 emergency_password、公网无 TLS 监听、匿名房间目录、Matrix 1.11 遗留未认证媒体、空 trusted_servers 与超大 max_request_size）。V3 增加 TOMLDecodeError 捕获、令牌空白剥离、bool 类型排除与带端口公网地址解析。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见，捕获 tomllib.TOMLDecodeError 返回 CDW-000，对 registration_token 执行 .strip() 防止纯空格绕过，在 max_request_size 整数判定中排除 bool，并支持 0.0.0.0:port/[::]:port 格式识别。

## 参考资料
- [Conduwuit Official Documentation — Configuration Reference (conduwuit.toml)](https://conduwuit.com/configuration.html)
- [Matrix Specification v1.11 — Authenticated Media Endpoints (MSC3916)](https://spec.matrix.org/v1.11/client-server-api/#content-repository)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
