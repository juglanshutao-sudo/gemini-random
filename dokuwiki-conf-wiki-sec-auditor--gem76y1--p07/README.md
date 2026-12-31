# DokuWiki local.php 配置安全审计器

- **批次与槽位**：`20270101-gem-76y1` / `P07`
- **类别**：C（自托管与DevSecOps配置安全审计）
- **状态**：已完成（V0–V3）
- **独立评审数**：1
## 项目概述

带 PHP 注释剥离与引号感知解析器的 DokuWiki local.php 离线安全审计工具（DKW-001~DKW-012），覆盖原始 HTML/PHP 执行、ACL 关闭、弱口令哈希、明文 baseurl、远程 API 与多值超管组权限越界。

## 真实需求证据

DokuWiki 生产实例中 $conf['htmlok']=1、$conf['phpok']=1、$conf['useacl']=0、弱哈希 passcrypt 与逗号分隔超管/远程 API 组误配 @ALL 是社区安全通告高频根因。

## 验证与复验结果

audit_dokuwiki.py --self-test PASS（insecure=10, hardened=0, comment_stripping_safe=True），V3 回归测试确认含分号字符串 'A;B'、http://evil-localhost.com 与 @admin,@all 均准确解析并告警。

## V3 独立评审修复记录

响应独立评审 NEEDS_FIX：(1) 重写 parse_dokuwiki_php 为引号感知状态机，修复字符串内分号截断及转义反斜杠问题；(2) DKW-009 改用 urlparse 精确比对回环主机；(3) DKW-007/010 支持逗号分隔且大小写无关的组令牌检测。

## 权威参照（≥3）

- [DokuWiki Official Security Guide](https://www.dokuwiki.org/security)
- [DokuWiki Configuration Settings Reference](https://www.dokuwiki.org/config)
- [OWASP Top 10: Security Misconfiguration (A05)](https://owasp.org/Top10/A05_2021-Security_Misconfiguration/)
