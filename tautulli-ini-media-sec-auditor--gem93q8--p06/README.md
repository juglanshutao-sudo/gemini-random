# Tautulli config.ini Plex 监控服务离线安全配置审计器

- **项目编号**：`tautulli-ini-media-sec-auditor--gem93q8--p06`（批次 `20270101-gem-93q8` / 槽位 `P06`）
- **类别**：`C` — 真实运维安全配置审计与协议调试器
- **入口文件**：`audit_tautulli.py`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

面向 Tautulli config.ini 的离线安全审计工具（12 项规则：Web UI 认证与密码哈希校验、API Key 32 位十六进制强度、HTTPS/反代头信任、Plex Token/SSL 验证、重复段与重复键扫描），自测不安全样例 0 分（12 项告警）、加固样例 100 分。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：修复 Reviewer A 指出的 3 项边界：为 ConfigParser 启用 inline_comment_prefixes=('#', ';')、预扫描并完整报告所有重复 section 与重复 option 至 TAU-DUP、在 http_hashed_password=1 时校验 bcrypt/pbkdf2/hex 哈希格式。

## 真实权威参照

- [Tautulli Official Wiki: Installation & Security Settings](https://github.com/Tautulli/Tautulli/wiki)
- [Tautulli GitHub Repository (config.py schema)](https://github.com/Tautulli/Tautulli)
- [Python Standard Library configparser Documentation](https://docs.python.org/3/library/configparser.html)
