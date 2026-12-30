# Jenkinsfile 声明式/脚本式流水线安全静态审计器 CLI

- **项目 ID**：`jenkinsfile-pipeline-sec-lint--gem18e5--p06`
- **所属批次**：`20261230-gem-18e5`（槽位 `P06`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`
- **真实需求证据**：Jenkins 官方安全公告长期强调 Groovy 双引号字符串插值导致凭据泄露与命令注入（CWE-78 / CWE-798），OWASP CI/CD Top 10 将流水线凭据与不安全容器配置列为高频高危风险。

## 项目简介

零依赖离线 Jenkinsfile 安全 Linter CLI（规则 JNK-001 至 JNK-006），检测 Groovy 双引号 sh 插值命令注入、硬编码凭据、latest/特权容器镜像、curl|sh 远程脚本执行与不安全权限。

## 使用与验证

运行 `python3 jenkinsfile_sec_lint.py --self-test` 执行自测，或 `python3 jenkinsfile_sec_lint.py <Jenkinsfile> --json` 输出结构化审计结果。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2（MAJOR）：V1 未检测多行 sh """...${VAR}...""" 插值注入；JNK-003 整行包含 credentials( 即可绕过同行其它硬编码密钥；未覆盖 Declarative 的 image: 'tag' 冒号语法与 --cap-add=ALL；未剥离 // 单行注释。
- **V3**：升级多行三引号 sh """...""" 状态机检测、按单个赋值语句独立检查 JNK-003、支持 image: 冒号语法与 --cap-add=ALL 检测并实现字符串感知的 // 注释剥离；--self-test 全通过（bad=5, good=0）。

## 权威参照（≥3）

- [Jenkins Official Security — Handling Credentials & String Interpolation](https://www.jenkins.io/doc/book/pipeline/jenkinsfile/#string-interpolation)
- [OWASP Top 10 CI/CD Security Risks (CICD-SEC-4 / CICD-SEC-6)](https://owasp.org/www-project-top-10-ci-cd-security-risks/)
- [Jenkins Pipeline Syntax Reference](https://www.jenkins.io/doc/book/pipeline/syntax/)
