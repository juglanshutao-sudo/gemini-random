# CapRover 自托管 PaaS 配置静态安全审计器

- **项目编号**：`caprover-config-paas-sec-auditor--gem80c5--p07`（批次 `20270101-gem-80c5` / 槽位 `P07`）
- **类别**：Category C | **探索项目**：否 | **真实需求证据**：是 | **独立评审数**：1
- **入口文件**：`audit_caprover.py`

## 项目简介
零依赖 Python CLI 静态安全审计器，覆盖 7 条 CapRover PaaS 核心安全规则（CPR-001~007），检测默认管理员密码 captain42、未强制 HTTPS、缺失自定义域名 SSL 及非加密远程镜像仓库。

## 真实需求证据
CapRover 自托管 PaaS 管理端拥有宿主机 Docker Socket 控制权；沿用默认密码 captain42、未开启 forceSsl、缺失自定义域名 HTTPS 或配置非加密私有镜像仓库将直接导致容器逃逸与整机沦陷。

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 1 名评审员）。
- **V3**：Reviewer-B 审阅结论 PASS_WITH_MINOR → V3 已修复 defaultPassword/captainPassword 空值回退并对省略协议头的非 HTTPS 远程镜像仓库告警，自测全过（insecure=7, hardened=0）。

## 权威参照（≥ 3 项）
- [CapRover Official Documentation — Security & HTTPS](https://caprover.com/docs/get-started.html)
- [CapRover GitHub Repository — Server Configuration](https://github.com/caprover/caprover)
- [CIS Docker Benchmark Security Recommendations](https://www.cisecurity.org/benchmark/docker)
