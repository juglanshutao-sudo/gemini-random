# MySQL / MariaDB my.cnf 安全加固配置审计器 CLI

- **项目 ID**：`mysql-mycnf-sec-hardening-auditor--gem19f3--p07`
- **所属批次**：`20261230-gem-19f3`（槽位 `P07`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`
- **真实需求证据**：CIS MySQL 基准与数据库安全审计高频排查 skip-grant-tables、通配 bind-address、local_infile=1 与未强制 TLS，离线 my.cnf 静态审计可直接嵌入运维发布流水线。

## 项目简介

零依赖离线 MySQL / MariaDB my.cnf 安全审计 CLI（规则 MYS-001 至 MYS-006），支持多段合并与 loose- 前缀，检测 skip-grant-tables、多值通配 bind-address、local_infile、symbolic_links、TLS 降级与空 secure_file_priv。

## 使用与验证

运行 `python3 mysql_sec_audit.py --self-test` 执行自测，或 `python3 mysql_sec_audit.py <my.cnf> --json` 审计数据库配置。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2（MAJOR）：V1 仅检查 [mysqld] 忽略 [mariadb]/[server]/版本段；未剥离 loose- 选项前缀；MYS-002 漏报逗号分隔多值 bind-address（如 127.0.0.1,0.0.0.0）与 ::0/[::]。
- **V3**：合并 [mysqld]/[mariadb]/[server]/mysqld-*/mariadb-* 全部服务端配置段、剥离 loose_ 前缀、按逗号拆分并校验多值 bind-address（含 ::0/[::]）；--self-test PASS（bad=7, good=0）。

## 权威参照（≥3）

- [MySQL 8.0 Reference Manual — Security Guidelines](https://dev.mysql.com/doc/refman/8.0/en/security-guidelines.html)
- [CIS Oracle MySQL Community Server 8.0 Benchmark](https://www.cisecurity.org/benchmark/oracle_mysql)
- [MariaDB Server Security & Hardening Documentation](https://mariadb.com/kb/en/securing-mariadb/)
