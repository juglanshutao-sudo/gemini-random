# stunnel.conf TLS 隧道安全加固离线审计 CLI

- **项目 ID**：`stunnel-conf-sec-auditor--gem24e1--p05`
- **批次**：`20261230-gem-24e1`（槽位 `P05`）
- **类别**：C · 离线安全配置审计 CLI
- **入口文件**：`stunnel_auditor.py`
- **当前状态**：已完成（V3） · 独立评审数：1

## 项目概述

针对生产 TLS 代理 stunnel.conf 的离线静态审计工具（支持 --json / --self-test），分节检查 root 降权（setuid/setgid）、chroot、TLS 最低版本、弱密码套件/ciphersuites、客户端 verifyChain/checkHost 与危险 OpenSSL options。

## 真实需求证据

运维与安全团队常将 stunnel 作为遗留明文服务（Redis/SMTP/内部 RPC）的 TLS 封装层，但默认配置易遗漏客户端 verifyChain/checkHost 导致 MITM 或误配 -NO_SSLv3/-NO_TLSv1 降级选项。

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 1 名独立只读评审审计。
- **V3**：修复 CRITICAL 大小写不匹配导致 -NO_SSLv3/-NO_TLSv1/-NO_TLSv1.1 漏报的缺陷；补齐 setgid=root/0、ciphersuites、ALL/DEFAULT/@SECLEVEL=0 检测及转义引号注释剥离。

## 权威参考资料

- [stunnel Official Manual Page (stunnel.conf)](https://www.stunnel.org/static/stunnel.html)
- [Mozilla SSL Configuration Generator & TLS Guidelines](https://wiki.mozilla.org/Security/Server_Side_TLS)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
