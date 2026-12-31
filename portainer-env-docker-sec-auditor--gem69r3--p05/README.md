# P05 · Portainer .env 与 docker-compose.yml 容器安全配置离线审计器

- **项目 ID**：`portainer-env-docker-sec-auditor--gem69r3--p05`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：C · 自托管安全配置审计与协议防御工具
- **入口文件**：`portainer_auditor.py`
- **独立评审人数**：1
- **真实需求证据**：是（面向生产自托管配置/协议安全审计高频痛点）

## 简介

面向自托管 Docker/Portainer 运维场景的零依赖离线安全审计 CLI，覆盖 10 条规则（PTN-01..PTN-10）：明文 9000 端口暴露、宿主机 docker.sock 读写挂载、privileged 特权模式、弱管理员密码、未固定镜像标签、Agent 密钥强度、Edge 证书跳过、不安全 CLI 标志、8000 隧道通配绑定与非 TLS 认证地址。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 指出 5 项边界问题：parse_dotenv 未正确处理带引号值后的行内 # 注释；compose 注释行会触发误报；PTN-01 误报 127.0.0.1 环回绑定；PTN-05 漏检带仓库前缀镜像；PTN-09/10 漏检 [::]:8000 与 ldap:// 明文协议。
- **V3**：重构引号感知的 parse_dotenv 与 strip_yaml_comments；PTN-01 排除环回绑定，PTN-02 严格匹配 :ro 边界，PTN-05 支持可选 registry 前缀，PTN-09 覆盖 [::]:8000，PTN-10 要求 https/ldaps；自测 11/11 缺陷检出且安全配置 0 误报。

## 参考资料

- [Portainer Documentation — Security & Hardening Best Practices](https://docs.portainer.io/admin/settings/authentication)
- [Docker Security — Protect the Docker Daemon Socket](https://docs.docker.com/engine/security/protect-access/)
- [CIS Docker Benchmark v1.6 — Container Runtime & Host Configuration](https://www.cisecurity.org/benchmark/docker)
