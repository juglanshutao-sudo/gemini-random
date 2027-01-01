# Watchtower (.env) Docker 自动更新配置离线安全审计器

- **项目编号**：`watchtower-env-autoupdate-sec-auditor--gem97u3--p05`
- **所属批次**：`20270101-gem-97u3`（槽位 `P05`，分类 `C` · 真实生态配置与协议离线安全审计工具）
- **入口文件**：`auditor.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：`V3 已完成`

## 核心摘要

面向真实 Docker 自托管生态（containrrr/watchtower）的离线 .env 安全配置审计工具，覆盖 WT-001~WT-009（未鉴权 HTTP API、明文 TCP Docker API、无范围全容器自动更新、高频轮询限流、明文通知凭据与调试日志泄露）。

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 1 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应独立评审（B）：升级 parse_env 支持引号感知与行内 # 注释剥离；WT-003 改为大小写不敏感 tcp://；WT-004 豁免 WATCHTOWER_MONITOR_ONLY=true；WT-005 在设置 WATCHTOWER_SCHEDULE 时豁免；WT-006/007 使用 urlparse 与 ${...} 凭据插值豁免；自测全通过（高危 0 分/8 项，加固 100 分/0 项）。

## 权威参照（≥ 3 项）

- [Containrrr Watchtower Official Documentation — Arguments & Environment Variables](https://containrrr.dev/watchtower/arguments/)
- [Watchtower HTTP API Mode Security Documentation](https://containrrr.dev/watchtower/http-api-mode/)
- [CIS Docker Benchmark — Protect the Docker Daemon Socket](https://docs.docker.com/engine/security/protect-access/)
