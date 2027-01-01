# SFTPGo `sftpgo.json` 与 `.env` 文件服务器安全审计器

- **项目编号**：`sftpgo-json-env-file-sec-auditor--gem84g9--p07`
- **所属批次**：`20270101-gem-84g9`（槽位 `P07`，类别 `C`）
- **探索研发**：否 | **真实需求证据**：是 | **独立评审数**：1
- **入口文件**：`sftpgo_sec_auditor.py`

## 简介

支持 JSON 与 `.env` 双格式的 SFTPGo 生产配置离线安全审计器，检出内置 Defender 暴力破解防护关闭、明文 HTTP WebAdmin/API 暴露、明文 FTP (`tls_mode=0`)、默认管理员引导项与弱口令、KMS 主密钥缺失等高危配置，支持 `--format` 显式模式与 CI 非零退出码。

## 运行与验证

运行 `python3 sftpgo_sec_auditor.py --self-test` 或 `python3 sftpgo_sec_auditor.py sftpgo.json [--format json|env] [--json]`。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并运行首轮自动化测试/基准实验。
- **V2**：完成 1 名独立评审审查并形成结构化缺陷清单。
- **V3**：独立评审 Reviewer-B 检出 JSON 非数字 `tls_mode`/`port` 崩溃隐患、`.env` `PORT=0` 误报、`TLS_MODE=00` 漏报、引号注释与缺少 `--format`/退出码 → V3 引入安全整型解析 `_safe_int` 并全部修复，自测全通过。

## 参考资料

- [SFTPGo Official Documentation — Configuration](https://docs.sftpgo.com/latest/configuration/)
- [SFTPGo Official Documentation — Defender Brute-Force Protection](https://docs.sftpgo.com/latest/defender/)
- [SFTPGo Official Documentation — KMS Secrets Encryption](https://docs.sftpgo.com/latest/kms/)
