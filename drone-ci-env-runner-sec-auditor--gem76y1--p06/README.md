# Drone CI Server & Runner .env 配置安全审计器

- **批次与槽位**：`20270101-gem-76y1` / `P06`
- **类别**：C（自托管与DevSecOps配置安全审计）
- **状态**：已完成（V0–V3）
- **独立评审数**：1
## 项目概述

面向 Drone CI Server 与 Runner 的离线配置安全审计工具（DRN-001~DRN-011），自动识别弱/低熵 RPC 与数据库密钥、开放注册、特权镜像通配符、TLS 跳过校验及非强制加密的 PostgreSQL 连接。

## 真实需求证据

自托管 Drone CI 在 Docker Compose 部署中频繁出现示例 DRONE_RPC_SECRET 未轮换、未设 DRONE_USER_FILTER 导致任意账号注册触发流水线、特权镜像通配符 '*' 与明文 RPC/DB 传输问题。

## 验证与复验结果

audit_drone_ci.py --self-test PASS（insecure=11, hardened=0, malformed=1），V3 回归测试确认低熵重复字符密钥与 sslmode=prefer 均被准确捕获。

## V3 独立评审修复记录

响应独立评审建议：DRN-001/DRN-005 增加唯一字符数熵检测（len(set(val)) < 8）；DRN-006 改用 parse_qs 强制校验 sslmode∈{require,verify-ca,verify-full}。

## 权威参照（≥3）

- [Drone CI Server Reference Documentation](https://docs.drone.io/server/reference/)
- [Drone Docker Runner Security & Privileged Images](https://docs.drone.io/runner/docker/configuration/reference/drone-runner-privileged-images/)
- [CIS Docker Benchmark & CI/CD Security Best Practices](https://www.cisecurity.org/benchmark/docker)
