# Redmine (configuration.yml / .env) 缺陷追踪系统安全配置审计器

- **项目 ID**：`redmine-config-tracker-sec-auditor--gem95s1--p06`
- **批次号**：`20270101-gem-95s1`（槽位 `P06`）
- **类别**：`C` — 安全配置审计与协议离线安全调试器
- **入口文件**：`audit_redmine.py`
- **当前阶段**：`V3`（已完成）

## 项目简介

纯离线 Python CLI 审计工具，面向 Redmine configuration.yml / .env 执行 RM-001 至 RM-008 共 8 项安全基线检查，V3 支持 YAML production/development 作用域隔离（避免 development 块覆盖 production）、行内 # 注释剥离、扩展 $( / ` / || 命令注入检测及密码长度校验（<12 字符），自测漏洞配置 8 项/0 分，加固配置 0 项/100 分。

## 真实需求证据

企业自建 Redmine 在升级或容器化迁移中常见 configuration.yml 弱 SECRET_KEY_BASE、关闭 SMTP TLS 校验（openssl_verify_mode: none）、SCM 命令路径注入或附件目录置于 public/ 导致未授权下载。

## 独立评审与 V3 复验记录

响应独立评审 Reviewer-A（NEEDS_FIX）：V3 增加 YAML 环境块作用域隔离、引号感知的行内注释剥离、RM-004 命令注入元字符加固（$( / ` / || / \n）及 RM-005 最小长度校验，回归自测 100% 通过。

## 权威参照（≥ 3 项）

- [Redmine Official Guide: Email & Application Configuration (configuration.yml)](https://www.redmine.org/projects/redmine/wiki/EmailConfiguration)
- [Ruby on Rails Security Guide: Session Storage & Secret Key Base](https://guides.rubyonrails.org/security.html)
- [MITRE CWE-78: Improper Neutralization of Special Elements used in an OS Command](https://cwe.mitre.org/data/definitions/78.html)
