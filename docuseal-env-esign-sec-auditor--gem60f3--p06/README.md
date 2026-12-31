# DocuSeal 自托管电子签章平台 .env 安全配置审计器

- **项目编号**：`docuseal-env-esign-sec-auditor--gem60f3--p06`（20261231-gem-60f3 · P06）
- **所属类别**：C · 自托管基础设施与协议安全审计工具
- **入口文件**：`audit_docuseal.py`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：已完成（V3）

## 项目简介

面向自托管电子签章系统 DocuSeal 的离线 .env 安全审计工具，检测弱/低熵 SECRET_KEY_BASE、FORCE_SSL=false、明文 HTTP HOST、远程 PostgreSQL 禁用或缺失严格 sslmode、多租户开放注册及非生产 RAILS_ENV。

## 真实需求证据

自托管电子签章承载具有法律效力的合同与个人身份信息，DocuSeal 社区部署常因遗漏 SECRET_KEY_BASE 随机熵、FORCE_SSL 或远程 PostgreSQL sslmode 导致会话伪造与传输明文风险。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 B 评定 PASS_WITH_MINOR：建议用 `urllib.parse.parse_qs` 替代子串匹配检查 `sslmode`，增加 `SECRET_KEY_BASE` 字符熵检测与 `.env` 键名大小写归一化。
- **V3（修复复验）**：已替换为 `parse_qs` 精确解析 `sslmode`、增加 `len(set(sk)) < 10` 低熵拦截、实现键名大写归一化与单引号字面保留，回归自测 `insecure=7, hardened=0` 通过。

## 复验结果

运行 `python3 -W default audit_docuseal.py --self-test` 通过：`DOCUSEAL SELF-TEST PASS: insecure=7, hardened=0`。

## 权威参照（≥3）

- [DocuSeal Self-Hosting & Environment Variables Documentation](https://www.docuseal.com/docs/self-hosting)
- [DocuSeal GitHub Repository](https://github.com/docusealco/docuseal)
- [Ruby on Rails Security Guide — Session & Force SSL](https://guides.rubyonrails.org/security.html)
