# P10 · Passbolt 团队密码管理器 (.env) 安全配置审计器

- **项目 ID**：`passbolt-env-pwmgr-sec-auditor--gem71t5--p10`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：C · 真实需求安全配置审计、协议调试与工程工具
- **入口文件**：`audit_passbolt.py`
- **独立评审数**：1

## 项目简介

面向真实开源团队密码管理器 Passbolt 的零外部依赖 Python .env 安全审计器，覆盖缺失/明文 HTTP APP_FULL_BASE_URL、PASSBOLT_SSL_FORCE 关闭、弱数据库密码、公开自注册开启、非法 OpenPGP v4 指纹（支持去空格规范化）、DEBUG 泄露与 SMTP 无 TLS。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：独立评审员 B 评 PASS_WITH_FIXES：指出布尔值仅识别 true/false/1/0 未兼容 yes/no/on/off、缺失 APP_FULL_BASE_URL 未报 HIGH、含空格分隔的 40 位十六进制 OpenPGP 指纹会误报。
- **V3**：扩展 TRUE_VALS/FALSE_VALS 兼容 yes/no/on/off，缺失 APP_FULL_BASE_URL 显式报 PB-MISSING-BASEURL (HIGH)，校验 OpenPGP 指纹前自动剔除内部空白；--self-test 100% 通过。

## 权威参照

- [Passbolt Official Documentation — Environment Variables Reference](https://www.passbolt.com/docs/hosting/configure/environment-reference/)
- [Passbolt API GitHub Repository (passbolt/passbolt_api)](https://github.com/passbolt/passbolt_api)
- [IETF RFC 4880 — OpenPGP Message Format (v4 Key Fingerprints)](https://datatracker.ietf.org/doc/html/rfc4880)
