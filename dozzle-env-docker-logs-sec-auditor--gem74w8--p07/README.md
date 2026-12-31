# P07 · Dozzle 实时 Docker 日志平台 (.env) 离线安全审计器

- **项目 ID**：`dozzle-env-docker-logs-sec-auditor--gem74w8--p07`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：C · 自托管配置与协议离线安全审计工具
- **状态**：已完成（V3）
- **独立评审人数**：1 名
- **入口文件**：`audit_dozzle.py`
## 项目简介

针对实时 Docker 日志查看器 Dozzle 的离线 .env 安全审计 CLI，检测公网无认证暴露、DOZZLE_ENABLE_SHELL 容器交互式 Shell 执行风险、无认证开启容器启停动作、远程 tcp:// Docker Socket 缺失完整 mTLS 密钥/证书对（DOZZLE_KEY 与 DOZZLE_CERT）及反向代理用户头缺失等风险。

## 真实需求证据

Dozzle 挂载 /var/run/docker.sock 并支持 Web Shell 与容器控制；一旦无认证暴露在非回环接口或通过未加密 tcp:// 连接远端 Docker 守护进程，极易造成容器及宿主机全面沦陷。

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：独立评审员 B 评 PASS_WITH_MINOR：指出纯 IPv6 地址如 DOZZLE_ADDR=::1 会被 rsplit(':', 1) 误截断为 ':' 导致误报，且远程 tcp:// TLS 仅检查 DOZZLE_KEY 未同时校验 DOZZLE_CERT。
4. **V3（修复与复验）**：引入 ipaddress.ip_address 优先识别裸 IPv6 地址，并要求远程 tcp:// 同时具备 DOZZLE_KEY 与 DOZZLE_CERT，同步升级 parse_env，自测与边界回归全部通过（insecure=5, hardened=0）。

## 运行方式

运行 `python3 audit_dozzle.py --self-test` 或 `python3 audit_dozzle.py path/to/.env --json`。

## 权威参考资料

- [Dozzle Docs — Authentication & Environment Variables](https://dozzle.dev/guide/authentication)
- [Dozzle GitHub Repository](https://github.com/amir20/dozzle)
- [Docker Docs — Protect the Docker Daemon Socket](https://docs.docker.com/engine/security/protect-access/)
