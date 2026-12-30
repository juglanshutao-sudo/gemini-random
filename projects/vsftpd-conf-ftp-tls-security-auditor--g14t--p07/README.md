# vsftpd FTP/FTPS 配置与 Chroot 安全审计器

- **批次 / 槽位**: `20261230-g14t` / `P07`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

静态审计 Linux/容器环境下的 `vsftpd.conf` 配置，针对 CVE-2025-44654 等 chroot 逃逸与明文传输风险，全面核查匿名登录、明文密码/数据通道、弱 TLS 版本（SSLv2/SSLv3/TLSv1）、弱密码套件、`allow_writeable_chroot`、`local_root=/` 与 `require_ssl_reuse=NO`。

## 核心机制

按 OpenSSL cipher-list 语义解析 `ssl_ciphers` 冒号分隔令牌并正确识别 `!` 否定前缀（如 `HIGH:!aNULL:!MD5:!RC4` 不误报），同时支持 `ssl_tlsv1`、匿名 SSL 允许与可写 chroot 越权检测，输出文本、JSON 与 SARIF 2.1.0。

## V2–V3 实测结果与验收结论

全部 V2 单元测试与红队用例 PASS：验证 `ssl_ciphers=HIGH:!aNULL:!MD5:!RC4` 零误报，同时精准检出 `ssl_ciphers=ALL:RC4`、`ssl_tlsv1=YES`、`allow_anon_ssl=YES`、`local_root=/`、`require_ssl_reuse=NO` 与缺失 `chroot_local_user=YES`。

## V2 独立对抗评审整改摘要

- 修复 `ssl_ciphers` 否定前缀 `!`（如 `!MD5`/`!RC4`）被误报为弱加密套件的重大缺陷，改为 OpenSSL 令牌级解析。
- 新增 `ssl_tlsv1=YES`、`allow_anon_ssl=YES`、`local_root=/` 与 `require_ssl_reuse=NO` 四项关键安全审计规则。
- 补齐引号感知注释剥离、SARIF 2.1.0 输出与规范错误退出码。

## 真实需求证据

- https://github.com/fauria/docker-vsftpd/issues/80
- https://github.com/advisories/GHSA-7p6v-p85q-3jvw
- https://github.com/fauria/docker-vsftpd/issues
- https://github.com/fauria/docker-vsftpd/issues/1

## 参考项目与文献

- https://manpages.debian.org/unstable/vsftpd/vsftpd.conf.5.en.html
- https://linux.die.net/man/5/vsftpd.conf
- https://github.com/InfrastructureServices/vsftpd/blob/master/vsftpd.conf.5
