# vsftpd.conf FTP 服务器安全加固离线审计 CLI (`P05`)

- **批次**：`20261230-gem-23d0` · **类别**：`C` (离线安全配置审计 CLI) · **入口**：`vsftpd_auditor.py`
- **独立评审数**：1 · **状态**：已完成 (`V3`)
- **需求证据**：针对真实运维/安全工程高频配置失误与已知 CVE/CWE 风险（已通过离线对抗用例验证）。

## 简介

离线审计 vsftpd.conf（支持 --json / --strict / --self-test），检测匿名登录、明文/旧版 SSL/TLS（SSLv2/SSLv3/TLSv1/TLSv1.1/禁用 TLSv1.2）、chroot 逃逸、seccomp 禁用、宽松 umask 与无界 PASV 端口。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：独立评审 #2 发现 2 项 MAJOR（行内 # 注释破坏值解析；漏检 ssl_tlsv1_1=YES、ssl_tlsv1_2=NO 与默认 ssl_tlsv1=YES）及 2 项 MINOR（umask 八进制范围、pasv 端口范围）。
- **V3 修复与复验**：V3 修复行内 # 注释剥离、补全 ssl_tlsv1_1/ssl_tlsv1_2 与默认 ssl_tlsv1=YES、严格 3 位八进制 umask 与 PASV 端口检查，自测 bad=11, good=0 全通过。

## 权威参照

- [vsftpd.conf(5) Official Manual Page](https://security.appspot.com/vsftpd/vsftpd_conf.html)
- [CIS Benchmark — Linux FTP Server Hardening](https://www.cisecurity.org/cis-benchmarks)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
