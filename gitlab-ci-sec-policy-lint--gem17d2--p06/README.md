# GitLab CI/CD 流水线安全策略静态扫描器

- **项目 ID**：`gitlab-ci-sec-policy-lint--gem17d2--p06`
- **批次**：`20261230-gem-17d2`（槽位 `P06`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **入口文件**：`gitlab_ci_sec_lint.py`
- **独立评审数**：1 名
## 项目简介

基于 PyYAML AST 的 .gitlab-ci.yml 安全策略扫描 CLI（规则 GLB-001 至 GLB-005），按 global/job 作用域精确检测未固定镜像、管道执行、硬编码凭据与不安全 DinD 配置。

## 真实需求证据

CI/CD 供应链攻击频发（未固定 :latest 镜像、curl|bash 远程执行、硬编码 glpat/AKIA 凭据、DinD 关闭 TLS 与安全扫描 job 设为 allow_failure: true 均属 OWASP Top 10 CI/CD Security Risks 核心风险）。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #2（CRITICAL）：V1 中 GLB-003 用 '$' not in s 易被含 '$' 的硬编码密钥绕过；GLB-001 漏报带端口的未固定镜像（registry.local:5000/app）；正则剥离注释破坏引号内 '#'；GLB-004 跨 job 全局误报。
- **V3（修复复验）**：改用 PyYAML 结构化解析；GLB-003 仅放行严格合法 CI 变量引用；GLB-001 仅检查最后一个 '/' 后的 tag 分隔符；GLB-004 按单 job 与 global variables 合并作用域独立判定；覆盖隐藏安全模板 job，自测 0 误报全通过。

## 真实权威参照

- [OWASP Top 10 CI/CD Security Risks](https://owasp.org/www-project-top-10-ci-cd-security-risks/)
- [GitLab CI/CD Security Best Practices & Pipeline Architecture](https://docs.gitlab.com/ee/ci/yaml/)
- [GitLab Docker-in-Docker TLS Configuration Docs](https://docs.gitlab.com/ee/ci/docker/using_docker_build.html)
