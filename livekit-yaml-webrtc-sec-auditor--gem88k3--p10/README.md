# LiveKit WebRTC SFU 媒体服务器 `livekit.yaml` 离线安全审计器

- **项目编号**：`livekit-yaml-webrtc-sec-auditor--gem88k3--p10`
- **所属批次**：`20270101-gem-88k3` (`P10`)
- **类别**：C — 离线安全配置审计与协议调试工具
- **入口文件**：`audit_livekit.py`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目摘要

面向自托管 LiveKit WebRTC SFU 实时音视频集群的离线 YAML 安全审计器，覆盖 LK-001 至 LK-010 共 10 条关键加固规则（默认 devkey 拦截、>=32 字符高熵密钥、TURN TLS 证书、HTTPS Webhook、Redis 认证与远程 TLS、房间人数上限、RTC UDP 端口范围及 Prometheus 绑定地址限制）。自测 10/10 检出，加固样例 100 分。

## 真实需求证据

真实需求证据：越来越多 AI 语音/视频代理与实时通信团队自托管 LiveKit SFU，生产环境若遗留 devkey: secret、未给 TURN/Redis 配置 TLS 或放开无上限 auto_create 房间，极易引发未授权 JWT 签发与带宽拒绝服务攻击。

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据安全评审意见完成 V3 修复：增加 YAML 根节点字典校验与端口范围安全整型转换；重写 LK-006 精确主机解析（放行 [::1]:6379 同时拦截 127.0.0.1.evil.com:6379）；LK-001/LK-004 改为大小写不敏感；LK-007 拦截 max_participants<=0；LK-010 拦截含 0.0.0.0/::/* 的通配符 bind_addresses 并增加 CLI 异常处理。

## 权威参考（≥3）

- [LiveKit Official Documentation — Self-Hosting & Configuration Reference](https://docs.livekit.io/home/self-hosting/deployment/)
- [LiveKit Server GitHub Repository — config-sample.yaml](https://github.com/livekit/livekit/blob/master/config-sample.yaml)
- [RFC 8827 — WebRTC Security Architecture (IETF)](https://datatracker.ietf.org/doc/html/rfc8827)
