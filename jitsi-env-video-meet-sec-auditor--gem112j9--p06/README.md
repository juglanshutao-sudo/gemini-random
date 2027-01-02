# Jitsi Meet Docker (.env) 视频会议离线安全配置审计器 CLI

- **项目编号**：`jitsi-env-video-meet-sec-auditor--gem112j9--p06`
- **所属批次**：`20270102-gem-112j9`（槽位 `P06`）
- **分类**：`C` — 离线安全审计与配置调试工具
- **入口文件**：`audit_jitsi.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`1`

## 项目简介

零依赖纯 Python 离线审计工具，面向 docker-jitsi-meet .env 配置核查 8 项核心安全策略（ENABLE_AUTH 建房鉴权、DISABLE_HTTPS、非回环明文 PUBLIC_URL、HTTP 跳转、Jicofo/JVB/Jigasi/Jibri 内部密钥缺失或弱口令、JWT_APP_SECRET 熵值与 JWT_ALLOW_EMPTY、访客大厅 ENABLE_LOBBY）。

## 真实需求证据

docker-jitsi-meet 是企业与教育机构最广泛使用的开源 WebRTC 视频会议方案之一，官方安全手册与社区 Issue 长期高发未启用 ENABLE_AUTH 导致任意访客滥用建房、未运行 gen-passwords.sh 导致组件密钥为空/弱口令、JWT_ALLOW_EMPTY=1 绕过认证等生产事故。

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：1 名独立评审（B）给出 PASS_WITH_FIXES：指出 parse_dotenv 需支持引号后注释与转义、PUBLIC_URL 回环白名单缺少 IPv6 ::1、以及核心密钥 JICOFO_AUTH_PASSWORD/JVB_AUTH_PASSWORD 完全缺省时未触发 JIT-005。
- **V3**：升级引号感知 dotenv 解析器、补全 ::1 回环白名单、对缺省核心组件密钥强制触发 JIT-005，并新增回归自测全部通过（insecure=0, hardened=100）。

## 权威参照（≥3）

- [Jitsi Meet Self-Hosting Guide — Docker Configuration](https://jitsi.github.io/handbook/docs/devops-guide/devops-guide-docker)
- [docker-jitsi-meet Official Repository & env.example](https://github.com/jitsi/docker-jitsi-meet)
- [Jitsi Meet Security & Authentication Architecture](https://jitsi.org/security/)
